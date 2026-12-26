"""Optional jeroen.nl price-forecast client (2026.12).

Fetches ``get_electricity_price_forecast`` from jeroen.nl's MCP endpoint
(JSON-RPC 2.0, no API key) on its own schedule, independent of the 15-
second planning cycle in coordinator.py/logic.py - a forecast refresh can
take up to ~60 seconds and must never delay (or be delayed by) a charge
decision. The coordinator reads whatever this client last fetched
synchronously (``get_forecast_for_compute``, no await) once per cycle.

Entirely optional: with the CONF_JEROEN_FORECAST_ENABLED checkbox off (the
default), ``enabled`` is False, nothing is ever fetched, and ``get_
forecast_for_compute`` always returns ``(None, None)`` - logic.compute()
then behaves exactly as it did before this feature existed. The User-Agent
jeroen.nl asked for needs a contact link, but there's nothing for the user
to type: it's this project's own public GitHub repo (JEROEN_CONTACT_URL in
const.py, the same URL manifest.json already publishes as
"documentation") - a standard "+<link>" self-identifier, same idea as a
well-behaved crawler's own User-Agent.

Scheduling (Timo's own documented rules for this, already in production in
his separate ESS Manager integration):
- Learn jeroen.nl's usual publish time(s) from the last 7 days of
  observed ``forecast_made_at_utc`` values (at least 2 within 30 minutes
  of each other, at most 3 learned times/day) - then poll every 15
  minutes from (15 minutes before) a learned time until a new forecast
  arrives, up to 2 hours.
- Separately, poll every 15 minutes from 13:00 onward (the EPEX day-ahead
  auction's usual publish time) until the forecast's own rows show
  tomorrow's prices as fully "known" (not still forecast-only).
- Poll every 15 minutes whenever the current quarter has no price at all
  in the last good response (a real gap, worth chasing quickly).
- Otherwise, fall back to every 3 hours once at least one publish time has
  been learned, or every 1 hour while still learning / right after a
  failed attempt.
- Never overwrite a good response with a failed/unreadable one. Ignore a
  forecast older than ``forecast_max_age_hours`` (logic.py's own job, see
  there) - known/real prices (the configured price entity) are entirely
  unaffected either way.

This module deliberately knows nothing about charge planning - it only
fetches, validates, and caches. All reasoning that USES the forecast
(what counts as "cheaper", what counts as a "high-price block", the two
decision mechanisms) lives in logic.py, same separation of concerns as
every other input.
"""
from __future__ import annotations

import json
import logging
from datetime import datetime, time, timedelta, timezone
from typing import Any, Optional

import aiohttp
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.event import async_track_time_interval
from homeassistant.helpers.storage import Store
from homeassistant.util import dt as dt_util

from .const import DOMAIN, JEROEN_CONTACT_URL

_LOGGER = logging.getLogger(__name__)

JEROEN_MCP_URL = "https://jeroen.nl/mcp"
JEROEN_TERMS_URL = "https://jeroen.nl/api-voorwaarden"

_STORAGE_VERSION = 1
_STORAGE_KEY_SUFFIX = "_jeroen_forecast_state"
_REQUEST_TIMEOUT_SECONDS = 60

_TICK_INTERVAL = timedelta(minutes=5)
_MIN_GAP_BETWEEN_ATTEMPTS = timedelta(minutes=4)
_MAX_WAIT_AFTER_LEARNED_TIME = timedelta(hours=2)
_LEARNED_TIME_LEAD_MINUTES = 15
_FALLBACK_INTERVAL_LEARNED = timedelta(hours=3)
_FALLBACK_INTERVAL_UNLEARNED = timedelta(hours=1)
_MADE_AT_OBSERVATION_WINDOW = timedelta(days=7)
_MADE_AT_CLUSTER_TOLERANCE_MINUTES = 30
_MAX_LEARNED_TIMES_PER_DAY = 3

_STATE_DATETIME_KEYS = ("last_good_made_at", "last_attempt_at")
_STATE_DATETIME_LIST_KEYS = ("made_at_observations",)

_DEFAULT_STATE: dict[str, Any] = {
    "last_good_rows": [],
    "last_good_made_at": None,
    "last_attempt_at": None,
    "last_attempt_failed": False,
    "last_attempt_error": None,
    "consecutive_failures": 0,
    "made_at_observations": [],
}


def _is_number(value: Any) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def _parse_iso(value: Any) -> Optional[datetime]:
    if not value:
        return None
    try:
        parsed = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except ValueError:
        return None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed


def _serialize_state(state: dict[str, Any]) -> dict[str, Any]:
    out: dict[str, Any] = {}
    for key, value in state.items():
        if key in _STATE_DATETIME_KEYS and isinstance(value, datetime):
            out[key] = value.isoformat()
        elif key in _STATE_DATETIME_LIST_KEYS and isinstance(value, list):
            out[key] = [v.isoformat() for v in value if isinstance(v, datetime)]
        else:
            out[key] = value
    return out


def _deserialize_state(stored: dict[str, Any] | None) -> dict[str, Any]:
    out = dict(_DEFAULT_STATE)
    if not stored:
        return out
    for key, value in stored.items():
        if key in _STATE_DATETIME_KEYS and isinstance(value, str):
            out[key] = _parse_iso(value)
        elif key in _STATE_DATETIME_LIST_KEYS and isinstance(value, list):
            out[key] = [d for d in (_parse_iso(v) for v in value) if d is not None]
        else:
            out[key] = value
    return out


def _resolve_rows(structured: dict[str, Any]) -> list[dict[str, Any]]:
    """Turn jeroen.nl's columns/rows table into a flat list of
    ``{"time_utc": iso-string, "price": float, "known": bool}``, one per
    quarter - ``price`` is ``known_market_price`` when present, else
    ``forecast_p50``. Rows with neither (and rows missing a timestamp) are
    dropped rather than guessed at.
    """
    columns = structured.get("columns") or []
    rows = structured.get("rows") or []
    try:
        idx_time = columns.index("time_utc")
        idx_known = columns.index("known_market_price")
        idx_p50 = columns.index("forecast_p50")
    except ValueError:
        return []
    out: list[dict[str, Any]] = []
    for row in rows:
        if not isinstance(row, (list, tuple)) or len(row) <= max(idx_time, idx_known, idx_p50):
            continue
        time_utc = row[idx_time]
        known_price = row[idx_known]
        p50 = row[idx_p50]
        is_known = _is_number(known_price)
        price = known_price if is_known else p50
        if not time_utc or not _is_number(price):
            continue
        out.append({"time_utc": str(time_utc), "price": float(price), "known": is_known})
    return out


def _learned_daily_times(observations: list[datetime]) -> list[time]:
    """Cluster observed ``forecast_made_at_utc`` times (last 7 days) by
    UTC time-of-day, within a 30-minute tolerance - a cluster of at least 2
    counts as "a learned publish time", capped at 3/day. Approximate: does
    not handle a cluster straddling midnight UTC, which isn't a real
    concern for the once/twice-daily publish times this is meant to learn
    (observed examples: 04:00 and 13:05).
    """
    if len(observations) < 2:
        return []
    minutes = sorted(o.hour * 60 + o.minute for o in observations)
    clusters: list[list[int]] = []
    for m in minutes:
        if clusters and (m - clusters[-1][-1]) <= _MADE_AT_CLUSTER_TOLERANCE_MINUTES:
            clusters[-1].append(m)
        else:
            clusters.append([m])
    learned = sorted(sum(c) // len(c) for c in clusters if len(c) >= 2)
    return [time(hour=(m // 60) % 24, minute=m % 60) for m in learned[:_MAX_LEARNED_TIMES_PER_DAY]]


def _has_row_for_now(now_utc: datetime, rows: list[dict[str, Any]]) -> bool:
    quarter_start = now_utc.replace(minute=(now_utc.minute // 15) * 15, second=0, microsecond=0)
    quarter_end = quarter_start + timedelta(minutes=15)
    for row in rows:
        row_dt = _parse_iso(row.get("time_utc"))
        if row_dt is not None and quarter_start <= row_dt < quarter_end:
            return True
    return False


def _tomorrow_complete(now_local_date, tzinfo, rows: list[dict[str, Any]]) -> bool:
    tomorrow = now_local_date + timedelta(days=1)
    found_any = False
    for row in rows:
        row_dt = _parse_iso(row.get("time_utc"))
        if row_dt is None:
            continue
        local_dt = row_dt.astimezone(tzinfo) if tzinfo is not None else row_dt
        if local_dt.date() == tomorrow:
            found_any = True
            if not row.get("known"):
                return False
    return found_any


_LEARNED_TIME_LEAD_MINUTES_TD = timedelta(minutes=_LEARNED_TIME_LEAD_MINUTES)


def _should_fetch_now(now: datetime, state: dict[str, Any]) -> bool:
    """Pure scheduling decision - see module docstring for the rules. Takes
    plain data (no HA/network) so it's unit-testable the same way
    logic.compute() is.
    """
    last_attempt_at = state.get("last_attempt_at")
    if isinstance(last_attempt_at, datetime) and (now - last_attempt_at) < _MIN_GAP_BETWEEN_ATTEMPTS:
        return False

    last_good_rows = state.get("last_good_rows") or []
    last_good_made_at = state.get("last_good_made_at")
    if not last_good_rows or last_good_made_at is None:
        return True

    now_utc = now.astimezone(timezone.utc) if now.tzinfo is not None else now.replace(tzinfo=timezone.utc)

    if not _has_row_for_now(now_utc, last_good_rows):
        return True

    if now.hour >= 13 and not _tomorrow_complete(now.date(), now.tzinfo, last_good_rows):
        return True

    learned_times = _learned_daily_times(state.get("made_at_observations") or [])
    for t in learned_times:
        window_start = datetime.combine(now.date(), t, tzinfo=now.tzinfo) - timedelta(
            minutes=_LEARNED_TIME_LEAD_MINUTES
        )
        window_end = window_start + _LEARNED_TIME_LEAD_MINUTES_TD + _MAX_WAIT_AFTER_LEARNED_TIME
        if window_start <= now <= window_end and last_good_made_at < window_start + _LEARNED_TIME_LEAD_MINUTES_TD:
            return True

    if last_attempt_at is None:
        return True
    fallback = _FALLBACK_INTERVAL_LEARNED if learned_times else _FALLBACK_INTERVAL_UNLEARNED
    if state.get("last_attempt_failed"):
        fallback = min(fallback, _FALLBACK_INTERVAL_UNLEARNED)
    return (now - last_attempt_at) >= fallback


def _parse_mcp_body(text: str, content_type: str) -> dict[str, Any]:
    """The MCP streamable-HTTP transport may answer as a plain JSON body or
    as a ``text/event-stream`` of ``data: <json>`` lines - handle both.
    """
    stripped = text.lstrip()
    looks_like_sse = "event-stream" in (content_type or "") or stripped.startswith(("event:", "data:"))
    if looks_like_sse:
        payload = None
        for line in text.splitlines():
            line = line.strip()
            if line.startswith("data:"):
                payload = line[len("data:") :].strip()
        if payload is None:
            raise ValueError("jeroen.nl: SSE response had no data: line")
        return json.loads(payload)
    return json.loads(text)


class JeroenForecastClient:
    """Owns the jeroen.nl HTTP fetch, its own restart-proof persisted
    state, and the scheduling decision above. Created once per config
    entry; ``async_start``/``async_stop`` mirror the coordinator's own
    lifecycle (called from __init__.py).
    """

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry, enabled: bool) -> None:
        self.hass = hass
        self._entry = entry
        self._enabled = bool(enabled)
        self._user_agent: str | None = None
        self._store: Store = Store(hass, _STORAGE_VERSION, f"{DOMAIN}_{entry.entry_id}{_STORAGE_KEY_SUFFIX}")
        self._state: dict[str, Any] = dict(_DEFAULT_STATE)
        self._unsub_timer = None

    @property
    def enabled(self) -> bool:
        return self._enabled

    async def async_start(self) -> None:
        if not self.enabled:
            return
        try:
            from homeassistant.loader import async_get_integration

            integration = await async_get_integration(self.hass, DOMAIN)
            version = integration.version
        except Exception:  # noqa: BLE001 - the User-Agent still works without a version
            version = "unknown"
        self._user_agent = f"HouseboatChargeManager/{version} (+{JEROEN_CONTACT_URL})"

        stored = await self._store.async_load()
        if stored:
            self._state = _deserialize_state(stored)

        self._unsub_timer = async_track_time_interval(self.hass, self._async_tick, _TICK_INTERVAL)
        await self._async_tick(dt_util.now())

    def async_stop(self) -> None:
        if self._unsub_timer is not None:
            self._unsub_timer()
            self._unsub_timer = None

    async def _async_tick(self, now: datetime) -> None:
        if not self.enabled:
            return
        if not _should_fetch_now(now, self._state):
            return
        await self._async_fetch(now)

    async def _async_fetch(self, now: datetime) -> None:
        self._state["last_attempt_at"] = now
        try:
            structured = await self._async_call_jeroen()
            rows = _resolve_rows(structured)
            made_at = _parse_iso(structured.get("forecast_made_at_utc"))
            if not rows or made_at is None:
                raise ValueError("empty or unparseable forecast response")
        except Exception as err:  # noqa: BLE001 - a bad fetch must never crash HA or the coordinator
            self._state["last_attempt_failed"] = True
            self._state["last_attempt_error"] = repr(err)
            self._state["consecutive_failures"] = int(self._state.get("consecutive_failures", 0)) + 1
            _LOGGER.warning("Houseboat Charge Manager: jeroen.nl forecast fetch failed: %s", err)
            await self._async_persist()
            return

        self._state["last_attempt_failed"] = False
        self._state["last_attempt_error"] = None
        self._state["consecutive_failures"] = 0
        self._state["last_good_rows"] = rows
        self._state["last_good_made_at"] = made_at
        observations = list(self._state.get("made_at_observations") or [])
        observations.append(made_at)
        cutoff = now - _MADE_AT_OBSERVATION_WINDOW
        cutoff_utc = cutoff.astimezone(timezone.utc) if cutoff.tzinfo is not None else cutoff.replace(tzinfo=timezone.utc)
        self._state["made_at_observations"] = [t for t in observations if t >= cutoff_utc]
        await self._async_persist()

    async def _async_call_jeroen(self) -> dict[str, Any]:
        session = async_get_clientsession(self.hass)
        payload = {
            "jsonrpc": "2.0",
            "id": 1,
            "method": "tools/call",
            "params": {
                "name": "get_electricity_price_forecast",
                "arguments": {"days": 7, "resolution": "quarter"},
            },
        }
        headers = {
            "Content-Type": "application/json",
            "Accept": "application/json, text/event-stream",
            "MCP-Protocol-Version": "2025-06-18",
            "User-Agent": self._user_agent or "HouseboatChargeManager/unknown",
        }
        async with session.post(
            JEROEN_MCP_URL,
            json=payload,
            headers=headers,
            timeout=aiohttp.ClientTimeout(total=_REQUEST_TIMEOUT_SECONDS),
        ) as resp:
            resp.raise_for_status()
            text = await resp.text()
            content_type = resp.headers.get("Content-Type", "")
        data = _parse_mcp_body(text, content_type)
        if "error" in data:
            raise ValueError(f"jeroen.nl returned an error: {data['error']!r}")
        structured = ((data.get("result") or {}).get("structuredContent")) or {}
        return structured

    async def _async_persist(self) -> None:
        try:
            await self._store.async_save(_serialize_state(self._state))
        except Exception as err:  # noqa: BLE001 - persistence failing must never break polling
            _LOGGER.warning("Houseboat Charge Manager: could not persist jeroen.nl state: %s", err)

    def get_forecast_for_compute(self) -> tuple[Optional[list[dict[str, Any]]], Optional[datetime]]:
        """Read synchronously (no await, no network) once per 15-second
        planning cycle. Returns the full cached row set (today through the
        forecast horizon) and when it was made - logic.compute() decides
        staleness and which quarters are actually new information.
        """
        if not self.enabled:
            return None, None
        rows = self._state.get("last_good_rows") or None
        made_at = self._state.get("last_good_made_at")
        return rows, made_at

    def diagnostics_status(self) -> dict[str, Any]:
        state = self._state
        now = dt_util.now()
        last_good_made_at = state.get("last_good_made_at")
        age_hours = None
        if isinstance(last_good_made_at, datetime):
            age_hours = round((now - last_good_made_at).total_seconds() / 3600, 2)
        last_attempt_at = state.get("last_attempt_at")
        return {
            "enabled": self.enabled,
            "user_agent": self._user_agent,
            "last_attempt_at": last_attempt_at.isoformat() if isinstance(last_attempt_at, datetime) else None,
            "last_attempt_failed": state.get("last_attempt_failed", False),
            "last_attempt_error": state.get("last_attempt_error"),
            "consecutive_failures": state.get("consecutive_failures", 0),
            "last_good_made_at": last_good_made_at.isoformat() if isinstance(last_good_made_at, datetime) else None,
            "last_good_age_hours": age_hours,
            "last_good_row_count": len(state.get("last_good_rows") or []),
            "learned_publish_times_utc": [
                t.strftime("%H:%M") for t in _learned_daily_times(state.get("made_at_observations") or [])
            ],
            "made_at_observations_count": len(state.get("made_at_observations") or []),
        }
