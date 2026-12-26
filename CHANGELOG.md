# Changelog

Every push to this repo gets a new version in
`custom_components/houseboat_charge_manager/manifest.json` and an entry
here - this is what lets HACS reliably tell installed instances an update
exists, since `houseboat-charge-manager-sync-and-push.command` publishes a
matching GitHub Release (tag `v<version>`) automatically as the last step
of every push (see the README) - a plain git tag on its own isn't enough
for HACS to notice.

Versions are **year.month.release**, like ESS Manager's own (as of
2026.10.0): the year and month the release is made, then a number counting
the releases in that month from 0 - `2026.10.0`, `2026.10.1`, ...,
`2026.11.0`.

## [2026.12.2] - 2026-12-26

### Added
- **Price card: a 3rd day, showing the jeroen.nl forecast.** Timo: "Breid
  ook de prijskaart uit met een 3e dag waarop de voorspelling te zien is,
  Als de prijzen van morgen nog niet bekend zijn dan is dat ook de
  voorspelling." The chart used to always reserve a fixed today+tomorrow
  (48h) window; it now widens to 72h whenever the jeroen.nl forecast
  reaches that far (new `forecast_tail` attribute, the exact same
  quarter-indexed list `logic.py` already computed internally for
  survive-the-peak/wait-for-cheaper, now also exposed for the card). The
  card simply appends the forecast tail right after the real/Nordpool-known
  prices (`all_price`) - whatever isn't a known price yet is the forecast,
  which naturally covers the rest of tomorrow too on a day it hasn't been
  published yet, exactly as asked, with no separate "is this known or
  forecast" logic needed. Forecast bars are drawn at reduced opacity with
  a small "jeroen.nl-voorspelling →" label at the boundary, get their own
  legend swatch, and are marked "(voorspelling)" in the tooltip and in the
  cheapest/most-expensive badges when the extreme falls in that range. With
  the forecast off/unavailable the chart is unchanged (still 48h, same as
  before this version).

## [2026.12.1] - 2026-12-26

### Changed
- **jeroen.nl forecast is now a plain on/off checkbox, not a text field.**
  Timo: "Dus ik moet zelf een link adres invullen? Kunnen we niet een
  vinkje maken die ik aanklik en de integratie doet de rest?" The
  "jeroen.nl forecast contact link/address" field asked for a value with
  nothing for the user to meaningfully choose - jeroen.nl's User-Agent
  requirement just needs *some* public, stable self-identifying link, and
  this project already has one: its own GitHub repo (the same URL
  `manifest.json` already publishes as `documentation`). The config field
  is now **"Enable jeroen.nl price forecast"** (`jeroen_forecast_enabled`,
  off by default) and the User-Agent's contact portion is a fixed constant
  (`JEROEN_CONTACT_URL` in `const.py`) - nothing to type, nothing sent
  anywhere beyond what was already public. No behaviour change beyond the
  setup step itself.

## [2026.12.0] - 2026-12-26

### Added
- **jeroen.nl price-forecast, built directly into the integration.** Timo
  already uses jeroen.nl's forecast (p10/p50/p90, up to 7 days ahead) in his
  separate ESS Manager integration and wanted it here too - discussed first,
  per his standing "bespreek eerst met mij hoe dit in dit programma past,
  voordat je iets bouwt": "Ik wil dat de jeroen.nl gewoon ingebouwd zit in de
  houseboat manager, waarom zou hij er sowieso los van moeten?" So this is
  NOT a separate HACS integration or entity - a new optional config field,
  **"jeroen.nl forecast contact link/address"** (`jeroen_forecast_contact`,
  `config_flow.py`/`jeroen_client.py`), left empty by default. With it set,
  a new `JeroenForecastClient` polls `https://jeroen.nl/mcp` (JSON-RPC 2.0,
  no API key) on its own schedule - entirely independent of the 15-second
  planning cycle, since a fetch can take up to ~60s and must never delay a
  charge decision - learning jeroen.nl's usual publish time(s) from the last
  7 days and otherwise falling back to hourly/3-hourly polling, per Timo's
  own documented rules for this (already in production in ESS Manager).
  Never overwrites a good cached response with a failed one; a forecast
  older than the new **"jeroen.nl: maximum forecast age"** tunable (default
  30h, mirrors jeroen.nl's own rule) is ignored entirely. The User-Agent
  (`<naam>/<versie> (+<contact>)`) is this program's own, separately
  approved by jeroen.nl - distinct from ESS Manager's. Nordpool (or whatever
  is already configured) remains the sole source of known today/tomorrow
  prices, unchanged; the forecast only ever extends the horizon BEYOND that,
  never replaces it. Diagnostics gained a `jeroen_forecast` section (last
  fetch time/age, failures, learned publish times).
- **"Survive the price peak."** Timo: "Eigenlijk moet hij kijken naar of hij
  het red over een hoog prijs blok heen." Every cycle, if the forecast shows
  an upcoming high-price block (price above the 14-day average by the new
  **"jeroen.nl: high-price block margin"** tunable, default +20% - a stable,
  SoC-independent yardstick, not the SoC-dependent price ceiling used for
  timing elsewhere, which would make a multi-day-ahead peak a moving
  target) lasting at least **"jeroen.nl: minimum high-price block length"**
  (default 1h), the planner checks whether the normally-planned charge
  target would leave enough energy (plus the **"jeroen.nl: peak-survival
  safety buffer"**, default +10%) to stay above the low-battery floor across
  it - projected back from the peak's own start, capped at **"jeroen.nl:
  peak-survival look-back window"** (default 36h), so a peak days away isn't
  judged as if the battery only ever drains from right now (it's normally
  topped up by ordinary day-to-day charging in the meantime - a genuinely
  SUSTAINED high-price stretch is unaffected by the cap, only how far back
  the pre-peak drain is counted). If not, the charge target is raised by
  exactly the shortfall (capped at 100%) - new attributes
  `forecast_survival_extra_kwh`, `forecast_peak_start_unit`/
  `_duration_units`, `is_forecast_peak_survival_active`. This is a
  deliberate divergence from jeroen.nl's own documented ESS Manager rule
  ("een hoge verwachting zorgt nooit voor extra inkoop nu") - confirmed with
  Timo directly: "Dat klopt, De ESS manager werkt met andere inkoop
  strategie enz." The two programs are intentionally allowed to disagree.
- **"Wait for a cheaper moment."** When the forecast shows a moment beyond
  the known today/tomorrow horizon at least **"jeroen.nl: wait-for-cheaper
  threshold"** (default 1 ct/kWh, matching jeroen.nl's own documented rule)
  cheaper than what the live search currently finds, the planner holds off
  actually starting a brand-new charge session on today's best price -
  `system_status` reads "Wait for start" instead of "Start charge" for
  exactly that one transition (`REASON_PLANNED_WINDOW`). Never overrides an
  already-charging session, a critical-SoC deadline plan, a voyage-forced
  charge, vacation mode, or the critical-SoC fallback start - each of those
  bypasses this entirely, confirmed with Timo as a hard requirement. New
  attribute `is_forecast_wait_active`.
- New **"jeroen.nl: forecast horizon used"** tunable (default 4 of the 7
  days jeroen.nl supplies - forecast quality drops further out) and two new
  standalone sensors (peak-survival extra energy, cheapest forecasted
  price).
- With no contact value configured, every part of this feature is a no-op -
  `forecast_rows` never reaches `logic.compute()`, every new attribute
  reads `False`/`None`, nothing else changes. Verified against a full
  regression pass with the forecast absent, plus dedicated scenarios for
  both new mechanisms, the deadline/voyage/vacation override paths, a
  stale forecast, and a timezone-aware multi-day run.

## [2026.11.6] - 2026-11-25

### Changed
- **Fixed price ceiling during a full-charge (calibration/balance) cycle.**
  Timo, reviewing the charge-window search with a diagnostics dump from
  25-11 09:04: "Voor een balanceerlading is het denk ik de moeite waard om
  de prijsdrempel wat te verhogen ... In het huidige systeem gaat de
  drempel naar beneden omdat de accu voller raakt, dit blokkeert feitelijk
  een 100% lading ALTIJD zolang de prijzen de 0 niet raken." The
  SoC-dependent ceiling (14-day average x (1 - (soc-floor)/(ceiling-floor)))
  hits 0 at `soc_ceiling_percent`, so the last stretch to 100 % could only
  ever clear it at zero prices. During a full-charge cycle the ceiling is
  now FIXED at the 14-day average + the new tunable **"Full-charge price
  ceiling margin"** (`full_charge_price_margin_percent`, default 10 %),
  independent of SoC. Outside a full-charge cycle nothing changes. All
  ceiling evaluations (search, price-trim, split filter, deadline gate,
  `price_limit`, `price_limit_at_window_start`) now go through one function,
  so they can't disagree. New attributes `is_fixed_price_ceiling` /
  `fixed_price_ceiling`. A calibration may now span several days: what
  doesn't fit under the ceiling simply waits for later prices ("Ik vind
  het niet erg als de balanceerlading over meerdere dagen getrokken
  wordt").
- **Every block must clear the ceiling on average - split blocks too.**
  ("Een blok moet gemiddeld de prijsdrempel halen.") The split search used
  to pick the cheapest split on total cost alone (since 2026-11-03 even
  when no block cleared the ceiling) and left judging it to the start gate.
  `_best_two_block_split` now takes per-block ceiling functions and returns
  the cheapest split whose blocks each clear their own ceiling. In a
  critical-SoC deadline split, block A (the safety part) stays exempt,
  block B does not.
- **Blocks never start or end on a quarter above their ceiling.** With the
  average rule alone the 25-11 plan was still accepted unchanged under the
  new +10 % ceiling (EUR 0.222): block A 09:00-15:30 (avg 0.206) opened on
  EUR 0.296 and ended in the 14:30-15:30 peak, block B 18:45-24:00 (avg
  0.218) opened on EUR 0.290 - the search/trim take the LONGEST placement
  whose average fits, so a cheap middle "pays for" expensive edges. New
  EDGE TRIM step strips such quarters off both ends of every block (the
  average still judges the block as a whole; a single pricey quarter in
  the middle is allowed). Exempt: below the SoC floor, and the front of a
  deadline block A. Quarters beyond the known prices are dropped too (they
  can't be judged). The flat-block extension may no longer re-add a quarter
  above the block's ceiling, and its backward extension stops before the
  block would fail the (SoC-dependent) ceiling at its new, earlier start -
  that mismatch made the plan flicker Standby <-> Wait for start. New
  attributes `edge_trim_units_a` / `edge_trim_units_b`. Result for 25-11
  08:57: 09:45-14:30 (avg 0.183) + 19:45-24:00 (avg 0.209) instead of
  09:00-15:30 + 18:45-24:00.

### Fixed
- **Split block B stayed on its original slot for the whole pause.** During
  the pause the reservation was only replaced by a fresh split's block B -
  but once block A has delivered part of the need a fresh search usually
  no longer splits, so B kept its original (peak-straddling) slot. Replay
  of the 25-11 state: B held at 18:45 on EUR 0.290 although a peak-free
  19:45-24:00 was cheaper. The reservation is now replaced by the fresh
  search's FIRST block (single block or block A of a fresh split) when it
  is cheaper on average and starts after block A's stop + cooldown; the
  fresh split's block B remains the fallback when the first block would
  fall inside the cooldown. With tomorrow's prices known (13:00) the same
  replay moves B to 22:00-06:00.
- **Block B re-inherited block A's critical-deadline flag.** A fresh
  reservation now carries the fresh search's own deadline status; only an
  unchanged reservation inherits it (`charge_plan_b_is_critical_deadline`
  follows the live reservation during the pause). On 25-11 the old flag
  would have let block B start at 18:45 regardless of price.
- **Reservation re-seeded every cycle on rounding alone.** The fresh
  average (rounded to 4 decimals) was compared against the unrounded
  locked average, so an identical window "won" and was re-reserved - and
  re-extended - every 15 minutes. Both sides are now rounded the same way.
- **Plans near the ceiling flickered between start times.** Several
  near-equal plans sit right on the SoC-dependent ceiling, and the SoC
  reading moves in 0.1 % steps (~EUR 0.0004 of ceiling): the displayed
  start hopped 03:15 <-> 03:45 <-> 04:00 every few minutes in the
  regression run. Fixes: SoC projections now drain over the real time to
  each quarter (`idx + lead_units`, the next quarter starts up to 15 min
  from now - not "now") instead of a saw-tooth that jumped at every quarter
  roll-over; and a hysteresis band (`CEILING_HYSTERESIS`, EUR 0.001) for
  the split filter, edge trim and extension cap - the previous cycle's
  blocks/quarters keep their status inside the band, newcomers must clear
  it. Not applied with the fixed full-charge ceiling (nothing noisy there).

### Card
- The price card draws the fixed full-charge ceiling as a flat dashed line
  (instead of the SoC-projected curve) and judges block B against it.

### Verification
- Replay of the 25-11 09:04 dump, reconstruction of the 08:57 decision and
  minute-by-minute day simulations from the real state (with and without
  tomorrow's prices) - new suite `sim_v2026116.py` (scratchpad): plan,
  tunable (0/10/25 %, missing key -> default), rule invariants over 240
  situations (both dumps, calibration + normal mode), block-B re-planning,
  no inherited deadline flag, stable reservation, fixed point + restart,
  calibration night without sliding. Existing `sim_deadline.py` now runs in
  normal mode (calibration rarely needs a deadline plan with the fixed
  ceiling) with its "identical to old logic" section replaced by the rule
  invariants; all green. Card rendered in Playwright without errors.

## [2026.11.5] - 2026-11-25

### Fixed
- **Charge plan slid forward all night and finally started on the morning
  price peak.** Timo, sharing a diagnostics dump from 25-11 08:02: "Ik vind
  de gekozen prijzen niet logisch kan je dat verklaren?" The charger had
  been running since 07:58 on a locked 08:00-14:45 window that opens with
  the morning peak (08:00-10:00 averaging EUR 0.255), while the whole
  cheaper night (02:00-06:00 ~ EUR 0.199) had passed without charging.
  The decision log showed why: from 22:15 the reserved plan always read
  "start next quarter" - every 15 minutes the start moved one quarter
  further (22:30 -> 23:00 -> ... -> 05:00 -> 08:00), status "Standby", never
  started - until SoC crossed `soc_critical_percent` (40 %) at 07:58 and the
  critical override started whatever the slid plan happened to be by then.
  Root cause - two parts of the logic disagreeing:
  1. The placement search picks the cheapest placement even when no
     placement clears the SoC-dependent price ceiling (deliberately, for
     splits, since 2026-11-03). With a calibration cycle's long need
     (~47 units, 11.75 h) that placement's block A sat at index 0 - "now" -
     every cycle.
  2. The start gate (`is_price_favorable`) only accepts a window priced at
     or below that ceiling, and the ceiling never anticipates the battery
     going critical: its SoC projection is clamped at `soc_floor_percent`,
     so the allowed price tops out at the 14-day average. The night blocks
     missed it by EUR 0.001-0.02, every cycle.
  So the plan was rejected, re-derived one quarter later, rejected again -
  and the only way out was the critical override, at peak prices. (The
  same clamp also kept `is_soc_critical_at_window_start` false, which is
  why the dashboard said "Standby" instead of "Wait for start".)

  Fix - a **critical-SoC deadline**: `units_to_soc_critical` (new
  attribute) is how many units until a no-charging drain at the 24 h
  average load takes the live SoC below `soc_critical_percent`. When that
  moment lies within the known prices and the normally chosen placement
  either wouldn't pass the start gate or would only start after it, the
  planner instead takes the cheapest placement whose (first) block starts
  no later than that deadline - single block or split, compared on total
  cost exactly like the normal search. That plan is flagged
  `is_critical_deadline_plan`; the flag travels with the reservation
  (`pending_plan_is_critical_deadline`, and for a split's block B
  `charge_plan_b_is_critical_deadline`, both restart-persisted) and the
  start gate accepts it (`is_deadline_gate_override`). Result: a real,
  fixed plan ("Wait for start", start time stays put) instead of a sliding
  one. A placement that already passes the gate before the deadline is
  untouched, and nothing changes when the deadline lies beyond the known
  prices (then there's still time to wait for tomorrow's publication).
  Already below `soc_critical_percent`, the existing below-floor/critical
  handling applies unchanged. The price card colours a deadline plan as
  favorable too.
- **A split's block B reservation was dropped while block A was
  charging (since 2026.11.2).** 2026.11.2's block-B reseed made the
  reservation follow PRE-START LOCK's `pending_plan_b_*` every cycle - right
  during the pause, but while block A charges that branch clears
  `pending_plan_b_*` to None, so on block A's second charging cycle the
  reservation vanished: `is_split_active` went false, block A stopped on
  `duration_elapsed` instead of `split_pause`, and no split ever got its
  second half. Now held verbatim while block A charges; the reseed during
  the pause is unchanged. Found while verifying the deadline split above.

### Verification
- Diagnostics replay of Timo's dump: identical to `last_result` apart from
  the three new attributes.
- `sim_night.py` / `sim_deadline.py` rebuild that night from the dump
  (same prices, tunables and load, minute-by-minute from 01:45, SoC 45 %):
  old logic slides every quarter and only starts on `soc_critical`; new
  logic starts at 01:45 on `planned_window`, block A stops on
  `split_pause`, block B starts after the cooldown, SoC never below 45 %,
  average price paid EUR 0.198 vs 0.204. With the first two night hours
  made artificially expensive, the plan's start time stays fixed across
  every cycle and the status reads "Wait for start" until it starts.
  Situations where the deadline lies beyond the known prices (SoC 80/90 %
  at 01:45, 09:00, 13:30) give results identical to 2026.11.4.
  Fixed-point and serialize/deserialize round-trip of a waiting deadline
  plan are stable; block B is retained across a block-A charging cycle.
- `sim_smoke.py`, the 2026-11-12 sample replay and the real-Home-Assistant
  diagnostics test (`test_diagnostics.py`) all pass. All `.py` compile,
  cards pass `node --check`.

## [2026.11.4] - 2026-11-11

### Added
- **Integration logo.** Timo: "Maak een leuk logo voor de integratie zodat
  ik die zie in Home assistant. Het schip is een klipperaak." Four
  directions were proposed (app icon, battery, sunset badge, single-colour
  glyph); Timo picked the sunset badge and then shared a side-view photo
  of the actual ship, so it was redrawn after it: a long, low hull with an
  almost straight sheer and a rounded stern, the raised aft cabin (roef)
  with lit windows, the mast just forward of midships, a mainsail with a
  short curved gaff and a long boom running out over the roef ("De giek
  van het zeil mag iets langer, het grootzeil is nu erg klein. De gaffel
  is wel goed."), staysail and jib on a long bowsprit, and the leeboard
  hoisted just aft of the mast with its broad end aft - silhouetted against
  a setting sun, with a lightning bolt cut out of the mainsail.
  Shipped as `brand/icon.png` (256 px) and `brand/icon@2x.png` (512 px)
  inside the integration folder: since Home Assistant 2026.3 custom
  integrations can carry their own brand images there and HA shows them
  automatically, no PR to `home-assistant/brands` needed. Both are trimmed
  to the badge's edge, transparent outside the circle, non-interlaced. The
  badge has its own dark rim, so one version works in both light and dark
  mode (no `dark_icon.png` needed). Editable source: `docs/brand/icon.svg`
  (kept outside `brand/`, which only accepts the fixed image filenames).
  The README now shows the logo at the top.

### Verification
- Rendered at 256/512 px and checked at 48 and 32 px (still clearly a
  sailing barge with a bolt). No Python or JavaScript changed; all `.py`
  files still compile and the cards pass `node --check`.

## [2026.11.3] - 2026-11-11

### Added
- **Home Assistant "Download diagnostics" support (`diagnostics.py`).**
  Timo: "Op dit moment kan ik alleen een sensor met zijn attributes delen,
  maar dit geeft nooit het complete beeld van wat de integratie doet.
  Gebruik de Diagnose mogenlijkheid van home assistant zodat we vanuit de
  integratie een diagnose bestand kunnen downloaden die ik hier weer kan
  delen voor troubleshooting." Settings -> Devices & services -> Houseboat
  Charge Manager -> three-dot menu -> *Download diagnostics* now produces
  one JSON file with:
  - `meta` - integration/HA version, time zone, coordinator health (last
    successful update, last error, which source sensors were missing in
    the last cycle, auto-trigger switch state);
  - `config` - the setup-wizard/options entity choices;
  - `tunables` - every number tunable, current value next to its default;
  - `source_entities` - live state + attributes of every configured
    source entity, including the price entity's full `today`/`tomorrow`
    lists, exactly as Home Assistant saw them;
  - `integration_entities` - every entity this integration created, with
    its state and whether it is disabled;
  - `last_result` - the complete result dict of the latest cycle (all
    ~150 derived values, also the ones no sensor shows);
  - `replay` - the **exact** `logic.compute()` inputs of that same cycle,
    including the full previous-cycle state (`prev`, not just the
    persisted subset). Feeding them back into `compute()` offline
    reproduces `last_result` 1-on-1, so a reported situation can be put
    straight into a simulation script instead of reconstructed by hand
    from screenshots. If `compute()` itself raised, `compute_error` says
    so and these are the inputs of the failing cycle;
  - `persisted_store` - what is saved to disk across restarts;
  - `decision_log` - an in-memory timeline (since the last restart/reload,
    max. 500 entries) of every cycle in which the plan or a decision
    changed: status, start/stop time, charge/pending plan A and B, split,
    locked target SoC, forced-charge triggers - each entry listing which
    fields changed, with SoC/price limit as context. Relative indices are
    logged as absolute day-units so the log doesn't churn every 15 minutes
    on its own.
  The file is also produced when setup failed or is being retried (then
  with config, tunables and source entity states only - usually exactly
  what's needed to spot the unavailable sensor).

### Changed
- `coordinator.py` now passes its config entry to `DataUpdateCoordinator`
  explicitly when the running Home Assistant supports it (2024.11+). Found
  while testing the above against a real Home Assistant core: relying on
  the implicit context variable is reported as deprecated, "breaks in HA
  2026.8". Older versions (`hacs.json` still allows 2024.6) keep the old
  call, so nothing changes there. `compute()` exceptions are now also
  logged with a full traceback instead of only the one-line
  `UpdateFailed` message.

### Verification
- Integration test against a real Home Assistant core (2026.2.3, entity
  registry loaded, real `DataUpdateCoordinator`): 40 quarter-hour cycles,
  then diagnostics generated. The file passes both Home Assistant's own
  JSON encoder and strict `json.dumps(allow_nan=False)`; replaying its
  `replay` section through `logic.compute()` gives a result identical to
  `last_result` on all 151 keys; the decision log starts with
  `(first cycle)` and only adds entries on real plan changes (11 over 40
  cycles). With the SoC sensor set to `unavailable` the next file shows
  `last_update_success: false` and names the missing sensor; with the
  coordinator not loaded it still produces config/tunables/source
  entities plus an explanatory note. Smoke scenario (`logic.py`
  unchanged) still passes.

## [2026.11.2] - 2026-11-10

### Fixed
- **Block B of an already-reserved split never got re-evaluated for as
  long as the pause lasted, however much better an opportunity turned up
  later.** Timo split a session, block A ran and finished, and block B
  got reserved for a middling evening price - but an hour or two later he
  noticed a genuinely cheaper stretch arriving overnight that the
  original search (made before block A even started) had no way to know
  about yet, and block B just sat there holding its stale, pricier slot.
  Root cause (`logic.py`, PRE-START LOCK's `awaiting_split_b` branch,
  2026.10.11): "no NEW split can be considered while one is already
  pending block B's start" meant literally never, for the whole pause -
  `pending_plan_b_*` (and, since SESSION LOCK-IN read the raw persisted
  value directly, the authoritative `charge_plan_b_start_unit`/
  `duration_units` too) were just copied forward verbatim every cycle,
  with this cycle's freshly-computed split search thrown away unused.
  Fixed by comparing the currently reserved block B's own average price
  against this cycle's fresh split search's block B, and reseeding onto
  the fresh one when it's genuinely cheaper - mirroring the reseed logic
  the non-split pending-plan branch already had. Deliberately NOT
  reseeded once the reservation is imminent (`is_start_imminent`) - by
  then there's no meaningful lead time left to act on a change - and
  never on timing or "a split still exists" alone, only on a real price
  improvement, so a reservation that's already the best available option
  is left untouched (verified as a genuine fixed point across repeated
  cycles, not just a one-off check). Verified against Timo's own live
  data end-to-end through `compute()`: the stale 22:45 reservation
  (~€0.223 avg) correctly moves to the fresh, cheaper overnight slot the
  live search finds, a reservation that's already optimal doesn't budge,
  and an imminent reservation stays put even when a cheaper slot exists
  elsewhere. Also includes the 2026.11.1 split-search fix below, which
  hadn't made it into a deployed release yet.

## [2026.11.1] - 2026-11-03

### Fixed
- **Split-session search was never even attempted when no single
  contiguous block could clear the live price ceiling.** Timo had a
  charge window picked that was "not optimal": a required 31-unit
  (7.75h) session, with a genuinely flat, cheap stretch in the price data
  that was narrower than 31 units - so the chosen single contiguous block
  spilled into the pricier shoulders on both sides of it just to reach
  the required width, exactly as he described ("het vlakke deel...nu
  gaat hij ook de duurdere delen in omdat hij redelijk breed is"). Root
  cause (`logic.py`, `_plan_window`): the split-session search
  (2026.10.11) was gated behind `price_limited_start_index >= 0` - i.e.
  only tried when some single contiguous full-duration window had
  already cleared the live price ceiling somewhere. For a session this
  wide, every possible contiguous placement is forced to straddle at
  least one of the day's price peaks, so NO placement ever clears the
  ceiling and `price_limited_start_index` stays `-1` - the split search
  was never even run, falling straight through to the plain cheapest
  (but still peak-straddling) single block. Fixed by dropping that
  precondition (keeping only "not below the SoC floor", unchanged) - the
  split search now always runs and is chosen exactly when it's cheaper in
  total than the single block (that comparison itself is unchanged), so
  this only adds cases where it can win, never forces a split. Verified
  against Timo's own live price data: for his exact 31-unit need, the
  single contiguous block cost 7.50 (avg €0.242/kWh) while the two-block
  split (a 21-unit block in the flat stretch + a separate, later 10-unit
  block) costs 7.02 (avg €0.227/kWh, ~6% cheaper) - confirmed end-to-end
  through `compute()`, not just the split search in isolation.

## [2026.11.0] - 2026-11-02

### Fixed
- **Status card showed the wrong kWh for an already-active, locked charge
  session.** Timo had a session actively running 12:30-16:45 (4h15,
  `charge_plan_duration_units`), but the card's "⚡ X kWh → NN%" stat read
  "0.5 kWh" - nowhere near enough for a 4h15 session at the configured
  charge speed. The "→ NN%" half was already correct (63%, the locked
  `charge_plan_target_soc`), but the kWh half (`_chargeBlock` in
  `houseboat-charge-manager-cards.js`) was hardcoded to
  `planned_charge_kwh_gross`, which is always a FRESH live-preview figure
  - today's `_plan_window()` result recomputed from the CURRENT live
  `charge_kwh` every single cycle, with no notion of "a session is
  already locked and running." By the time Timo looked, SoC had risen
  enough during the session that a brand new search starting from scratch
  found only a tiny remaining gap against today's live target - a
  real number, just the wrong question: the actual locked session,
  decided earlier from a lower SoC, was still committed to its own
  larger, already-locked target. Fixed by adding `charge_kwh_remaining`/
  `charge_kwh_remaining_gross` to `logic.py` - the energy still needed
  from the LIVE SoC to reach the SAME `locked_target` (`charge_plan_
  target_soc` -> `pending_plan_target_soc` -> `projected_end_soc`) that
  `target_soc` already uses - and pointing the status card at it instead,
  falling back to the old figure for older sensor data. Verified: for
  Timo's own numbers (SoC 40.1% -> locked target 62.86%, battery 37 kWh,
  92% charger efficiency) this comes out to 9.15 kWh gross, which lines
  up with the session's own charge speed x remaining duration
  (2.17 kW x ~4.25 h =~ 9.2 kWh) - and the full regression suite plus a
  Playwright card-preview render (now showing "9.2 kWh -> 63%") both
  confirm it.

## [2026.10.30] - 2026-10-30

### Fixed
- **`soc_at_window_start` projected ABOVE the live SoC when the battery was
  already below the floor.** Timo's battery was at 30.1% (floor 40%), an
  imminent charge window (45 min out) was clearly going to be needed, but
  the price card showed it red/unfavorable and the SoC line jumped
  steeply up to the floor right before the window started, then stayed
  flat through the whole thing instead of rising. Root cause (`logic.py`):
  `soc_at_window_start = max(soc - drain_per_unit * units_ahead,
  soc_floor)` - the floor was meant as a believable lower bound on a
  short no-charging drain (if a pure drain would carry us past the floor,
  the below-floor logic would already have intervened first) - but that
  reasoning only holds when `soc` starts ABOVE the floor. Once `soc` is
  already below it (`is_below_soc_floor`), `max(..., soc_floor)` instead
  projects the SoC UPWARD to the floor regardless of how little time has
  passed, which is backwards for a plain drain projection. That one
  inflated value fed three things at once: `soc_at_window_start` itself
  (30.1% -> a nonsensical 40%), `price_limit_at_window_start` (computed
  as if SoC had already recovered to the floor, instead of the
  more-lenient-than-floor limit a still-below-floor SoC should get), and
  `is_soc_critical_at_window_start` (wrongly `False`, which suppressed
  the critical-SoC override the price card uses to force a window
  favorable regardless of price). Fixed by only applying the
  floor-as-lower-bound when `soc >= soc_floor`; below the floor the drain
  projection now continues naturally, bounded only at 0. Verified: the
  above-floor case (where the old clamp-to-floor behavior is actually
  correct) reproduces identically; the below-floor case now projects a
  realistic ~29.96% instead of 40%, `price_limit_at_window_start` lands
  within a cent of the live `price_limit` (as it should for a 45-minute
  gap) instead of artificially low, and `is_soc_critical_at_window_start`
  correctly flips to `True` - which is what actually fixes the price
  card: the critical override now kicks in, the window renders blue, and
  the SoC line rises smoothly through it instead of front-loading a fake
  jump and flatlining. Confirmed against Timo's own live sensor dump via
  the Playwright card-preview harness.

## [2026.10.26] - 2026-10-26

### Fixed
- **Price card: block B of a split session was always colored off block A's
  favorability, never its own.** Timo noticed on the live chart that the
  first (nearer) charge block was clearly going to be skipped - its average
  price doesn't clear `price_limit_at_window_start` - yet the card's
  projected price-limit/SoC curve still rose through it as if it would
  charge, and the second block was shown the same color as the first
  regardless of whether its own, much cheaper price would actually clear
  the limit by the time it starts. Root cause, both symptoms: `drawWindow`
  for block B never got its own color (it silently fell back to block A's
  `windowColor`), and the projected-SoC waypoints builder always assumed
  block A executes, so block B's baseline SoC - and therefore the limit it
  has to beat - was computed as if A had already charged, even when A's own
  check says it won't. Fixed by judging each block's favorability
  independently: block B's own average price (`split_b_average_price` /
  `pending_plan_b_average_price`) is now compared against the price limit
  projected at ITS OWN start, computed as if block A is skipped (straight
  drain through A's slot) rather than inheriting A's assumed rise. Whichever
  block(s) actually clear their own bar carry the full projected rise to
  `projected_end_soc`; a skipped block just drains like any other idle
  stretch. Verified against Timo's own live sensor dump (block A: 0.089
  avg vs. 0.0756 limit - unfavorable/red; block B: 0.0611 avg vs. 0.1045
  limit once correctly projected off the drained, not charged, baseline -
  favorable/blue) via the Playwright card-preview harness - matches exactly
  what Timo predicted by eye ("als ik de stijgende lijn doortrek alsof de
  eerste sessie niet bestaat gaat hij die [tweede] denk ik wel pakken").

## [2026.10.25] - 2026-10-25

### Added
- **New tunable: "Negative-price charging threshold"** (`price_negative_threshold`,
  default **-0.05 €/kWh**). Timo noticed the system had just started an
  opportunistic charge session purely because the live price ticked
  fractionally below zero, and asked for a bit more margin: "Die prijs
  moet wel iets verder negatief zijn" - any price under 0.0 was enough to
  trigger `is_price_negative` (and override the normal plan/stop
  conditions for as long as it held), which is noise-prone since price
  feeds can wobble a few tenths of a cent either side of zero. The check
  (`logic.py`, `is_price_negative`) now compares against this new number
  entity instead of a hardcoded `0.0`, so a real, worthwhile dip is
  required before forced charging kicks in - set it back to 0 to restore
  the old "any negative price" behavior. Shows up as a new number entity
  in Settings -> Devices & services -> Houseboat Charge Manager, grouped
  with the other live-decision thresholds (charging-detected, any-draw,
  high shore-load).

## [2026.10.24] - 2026-10-24

### Fixed
- **No, the engine did not correctly handle the DST "fall back" change**
  (Timo asked specifically, prompted by today's Nordpool data visibly
  having more price blocks than usual - the 2026-10-25 day genuinely has
  100 15-minute slots, not the usual 96, since local clocks repeat the
  02:00-03:00 hour). `interval_start_unit` - the position used to index
  into `price_today`/`price_tomorrow` for literally everything the engine
  decides - was computed as `now.hour * 4 + now.minute // 15 + 1`, naive
  wall-clock arithmetic that can't tell the repeated hour's two
  occurrences apart. From the transition onward for the rest of that day,
  this read a flat 1 hour (4 units) behind where it should, i.e. the
  engine would plan and judge prices against the PREVIOUS hour's slot
  instead of the real current one, self-correcting only at the next local
  midnight. Same root problem (a flat `UNITS_PER_DAY=96` assumed for every
  day) also affected `_fmt_unit_clock` (unit-to-clock-time display - units
  96-99, the long day's genuinely-still-today extra hour, rendered as
  "Morgen 00:00"-"00:45" instead of "23:00"-"23:45") and `_rebase_unit` (a
  locked plan surviving the night's own midnight would have been
  rebased by the wrong, flat 96 instead of the real 100).

  Fixed by switching all three to real-elapsed-time arithmetic off two
  genuine timezone-aware datetimes instead of flat unit-count assumptions
  - new `_units_since_midnight`/`_real_minutes_between`/`_add_real_minutes`
  helpers. Caught and fixed a second bug while building this: plain `-`/`+`
  on two AWARE datetimes with a fold-aware tzinfo (zoneinfo) is *not*
  reliably DST-correct in CPython either (confirmed empirically - it
  silently drops the extra folded hour), so these go through `.timestamp()`
  instead, which doesn't have that problem; naive (no-tzinfo) datetimes -
  used throughout this project's own test scripts - keep plain
  subtraction/addition, unaffected, with no DST concept to get right in
  the first place. Verified: a dedicated DST simulation script confirming
  correct unit counts/clock labels/rebasing across the actual 2026-10-25
  transition (including the ambiguous 02:00-03:00 hour's two distinct
  `fold` values), a full end-to-end `compute()` run with a realistic
  100-entry price array for that day confirming the right price slot gets
  read as "now", and a before/after diff against the previously-shipped
  logic.py across a wide spread of ordinary (non-DST) times and an
  ordinary midnight-crossing locked-plan scenario, confirming zero
  behavior change there.

  Known follow-up, NOT included here: the price chart's own x-axis still
  spaces price bars evenly by array index assuming a flat 96-per-day,
  while the "now" line and charge-window highlighting are positioned by
  real elapsed time - on this one day a year they can visually drift
  apart by up to an hour for the portion of the chart after the
  transition (self-corrects the next day). This is cosmetic only, not
  part of the planning engine the fixes above cover - flag it if you want
  that looked at separately.

## [2026.10.23] - 2026-10-24

### Fixed
- **Price card: the "Prijslimiet" projection line ignored the charge plan
  entirely.** It projected SoC forward with its own simple "always
  draining" formula - so while the SoC line correctly showed SoC rising
  during a planned charge window, the price-limit line kept climbing
  straight through that same window as if SoC were still dropping, even
  though price_limit is itself a function of SoC and should fall as SoC
  rises (a fuller battery lowers how much you're willing to pay). The two
  lines visibly disagreed about what SoC was doing at the same point in
  time (Timo noticed this comparing them side by side). Fixed by having
  both lines read from one shared set of projected-SoC waypoints (now ->
  drain to soc_at_window_start -> rise through the charge window(s),
  split proportionally for a split plan -> drain again to the end of the
  48h horizon) instead of each computing - and disagreeing on - its own.
  The price-limit line now dips during a planned charge window and rises
  again afterward, matching the SoC line's shape inverted, same as the
  sensor's own price_limit genuinely behaves.

## [2026.10.22] - 2026-10-24

### Fixed
- **Version bump only, no code change from 2026.10.21** - `v2026.10.19`,
  `v2026.10.20` and `v2026.10.21` all exist as real GitHub Releases, but all
  three ended up tagging the *same* commit as `v2026.10.18`: a silent
  `git commit` failure in `houseboat-charge-manager-sync-and-push.command`
  (now fixed, see its own history) meant the repo's actual pushed content
  never advanced past `.18` while the release step - which reads the
  version straight from the on-disk manifest.json, not from git - kept
  cutting new, correctly-numbered releases on top of that stale commit.
  HACS has no way to know those three release tags don't actually contain
  what their version number promises, and won't re-offer an "update" to a
  tag it's already seen - so this just mints a fresh, never-before-seen
  version number to get a release that's actually backed by the real
  `.21` content (the status-card timeline color fix + the stuck-setup-retry
  fix) onto GitHub where HACS will offer it.

## [2026.10.21] - 2026-10-24

### Fixed
- **A failed first refresh could leave the integration permanently stuck
  instead of retrying cleanly.** `async_setup_entry` forwards `number`/
  `sensor`/`switch` setup *before* the coordinator's first refresh (needed
  so the coordinator can read already-saved tunables from `number.py` on a
  reload), but didn't undo that if the first refresh then failed - e.g. a
  sensor still unavailable right after boot, or an exception inside
  `logic.compute()`. That failure normally becomes `ConfigEntryNotReady`,
  which Home Assistant retries automatically, but with the platforms left
  registered, the retry's own `async_forward_entry_setups` call immediately
  errored with `ValueError: ... has already been setup!` for all three
  platforms - replacing the real, retryable error with a permanent one
  (Timo hit this after updating: logs showed only the "already been setup"
  errors, with the actual first-refresh failure masked). `async_setup_entry`
  now unloads the platforms it just forwarded before re-raising, same
  cleanup `async_unload_entry` already does, so a bad cycle produces a
  normal retry (and a visible underlying error in the log) instead of a
  wedged entry.

## [2026.10.20] - 2026-10-24

### Fixed
- **Status card: the history timeline/status dot had charging (Actief) in
  red and Cooldown in blue** - backwards from the rest of the dashboard,
  where blue (`buy_color`) consistently means "charging" (the CHARGE
  tile, the price chart's planned/historical blue blocks). That swap was
  made in an earlier 2026-10 change specifically to match the red the
  CHARGE block/price chart use for an *unfavorable/forced* charge, but in
  practice it just made the timeline contradict the dashboard's own color
  language once seen side-by-side (Timo: "staan rood en blauw andersom?").
  Actief now uses the card's own `buy_color` (blue, same as everywhere
  else charging is shown); Cooldown gets its own muted amber instead of
  blue, so it stays visually distinct from both charging and plain idle;
  "100% mode" (forced/non-price-driven charging, e.g. a calibration
  cycle) keeps the vivid red, now correctly read as the one state that's
  actually non-favorable rather than as "charging" in general.

## [2026.10.19] - 2026-10-24

### Added
- **Price card: SoC line, now backed by real history before "now".**
  Shown as a preview first (purely a forward projection from the live
  SoC), then extended once it became clear a separate Victron SoC
  sensor with recorder history is actually available: the already-
  elapsed part of today is now the REAL measured SoC (solid line),
  joined at "now" to the same forward-looking projection as before
  (drain to the planned window, rise through it, drain again - see
  2026-10's own comment in the card), now drawn dashed to mark it as an
  estimate rather than a measurement, matching the price-limit line's
  existing dashed convention. New card option `soc_entity`: the
  recorder-tracked battery SoC sensor's entity_id - without it the card
  falls back to projection-only (dashed from "now" onward, nothing
  before it), same as before this entry. `show_soc` (default `true`)
  turns the whole line off; `soc_color` picks its color. Own 0/50/100%
  axis on the chart's right edge, own legend entry.

## [2026.10.18] - 2026-10-24

### Added
- **The price card now also shows today's already-finished charging
  sessions**, as the same shaded blue block (and bottom streak) the
  planned/live window already uses - not just the upcoming plan. Reads
  the sensor's own state history (the same recorder query the status
  card's timeline already uses) for today, keeps only the segments
  where the state was actually a charging state (`Actief`/`100% mode`),
  and draws one block per session, without its own time label (to avoid
  crowding the chart when several short sessions happened). Only
  today's portion is ever shown, since the chart's left edge is always
  local midnight - a historical block from before today would be off
  the left edge of the chart anyway. Re-checks every 5 minutes so a
  session that starts or stops while the card is open shows up without
  a reload. New card option `show_history` (default `true`) turns it
  off. Requested via this chat after shipping the look-ahead planning
  change, to also see where charging actually already happened today on
  the same chart.

## [2026.10.17] - 2026-10-24

### Changed
- **The look-ahead SoC projection from 2026.10.16 is no longer only shown
  on the dashboard - it now actually feeds the plan.** Until now, the
  window search/price-trim/split-search/flat-block-extension pipeline
  always sized itself from the LIVE charge_kwh/charge_time_units, even
  when the window it landed on sat far enough in the future that the
  battery would genuinely have drained to a lower SoC - and therefore
  had a bigger real energy gap to the target - by the time it actually
  started. That meant a long, flat/cheap stretch far ahead could get
  under-planned: the search would size for today's smaller gap, and the
  state machine's voltage-reached bypass would only discover the extra
  real need live, once charging, potentially running on past the cheap
  stretch into a pricier period. Now, after the search finds a
  candidate window, the projected SoC at that window's own start
  (`soc_at_window_start`'s own drain formula, unchanged) is used to
  recompute the energy need, and if that is meaningfully bigger than
  the live figure, the ENTIRE search/price-trim/split/extension
  pipeline is re-run with the bigger need - which can land on a
  longer, or even differently-placed, window, not merely a longer
  bolt-on extension of the same spot. Bounded to a handful of passes
  (self-limiting in every scenario tried - a pass only grows the need
  further if the window moved even further out than the previous pass
  already accounted for). New attributes exposed: `charge_kwh_planned`,
  `charge_time_units_planned` (what the pipeline actually searched
  with) and `charge_plan_lookahead_adjusted` (whether a correction
  happened at all this cycle). `charge_kwh`/`charge_time_units`
  themselves keep reporting the live, right-now snapshot - unchanged,
  still what `has_charge_need` and friends key off.
  `projected_charge_kwh_at_window_start` (2026.10.16) stays as the
  simple, dashboard-facing "what does the need look like at the
  window's current start" figure; once a plan is settled it now
  typically lands very close to `charge_kwh_planned`, acting as a nice
  cross-check between the two. Scope note, same as 2026.10.16's: this
  only projects the PRIMARY window (block A) - block B's start in a
  chosen split is not adjusted this way, since its true projected SoC
  would need to account for block A's own delivered energy plus drain
  during the pause, not simple linear drain from "now". Requested via
  this chat as a direct follow-up to 2026.10.16's informational-only
  preview, once it became clear the user wanted the bigger future need
  actually planned for, not just displayed.

## [2026.10.16] - 2026-10-24

### Added
- **Forward-looking preview of the charge need: `projected_charge_kwh_at_window_start`**
  (plus its supporting `projected_battery_energy_at_window_start`). Until now
  the dashboard only showed `charge_kwh`/`battery_energy`, both based on the
  LIVE SoC right now - accurate for what actually gets planned (nothing
  locks in until the window is imminent, at which point live SoC and SoC-at-
  start are practically the same value), but not very informative about what
  will actually happen if the chosen window sits far in the future and the
  battery keeps draining in the meantime. The existing `soc_at_window_start`
  projection (already used internally to feed the dynamic price ceiling) is
  now also used to compute what the energy gap/`charge_kwh` would look like
  AT that projected SoC, purely for display. This is informational only - it
  does **not** feed back into `charge_kwh`, `charge_time_units`, or the
  window search itself, which deliberately stay on the live SoC for the
  reason above. Scope note: this currently covers the primary window
  (block A) only, not block B's start in a split session - block B's true
  projected SoC would need a different calculation (accounting for the
  energy block A delivers plus drain during the pause in between, not a
  simple linear drain from "now"), which isn't implemented yet. Requested
  via this chat, after noticing a day with a long flat/cheap stretch where
  it would help to see the expected SoC at the moment of starting, not just
  right now.

## [2026.10.15] - 2026-10-24

### Changed
- **A full charge cycle's planned duration (`charge_time_units`) now
  includes the balance-settle hold time**, not just the existing
  calibration grid buffer. A calibration/voyage-hold cycle only ever
  completes once `is_balance_settled` (voltage full + cells balanced,
  held for `balance_settle_minutes`) - so for exactly this cycle type,
  that hold is a certainty, not a maybe, the moment the cycle starts.
  Previously only `calibration_grid_buffer_minutes` was added to the
  planned duration; `balance_settle_minutes` was left out entirely, so
  the window search (and, when a split is chosen, the split search) sized
  itself for too little time. The real session already ran longer when
  needed - the state machine's voltage-reached bypass (2026.10.11) keeps
  charging past the planned duration regardless of price until settled -
  but that only discovers the extra time live, after the planned window
  (and whatever cheap/flat stretch it sat in) has already passed, so the
  settle tail could land anywhere, cheap or not. Planning for it up front
  lets the search place the WHOLE required stretch - settle hold
  included - inside a cheap/flat period when one is available, instead of
  only the bulk-charge portion. New attribute `balance_settle_buffer_minutes`
  exposed alongside the existing `calibration_grid_buffer_minutes`, same
  gating (`is_full_charge_cycle`). Found and designed via this chat after
  looking at a live "Wait for start" dump on an unusually flat/cheap day -
  spotted that the planned window stopped well before the day's cheap
  stretch actually ended, which was being left entirely to chance.

## [2026.10.14] - 2026-10-23

### Changed
- **Flat-block extension for a chosen split now judges and extends each
  block on its own terms**, instead of only ever touching block A's
  backward direction (2026.10.13). Per the user's explicit design: each
  block gets its own average price and threshold (previously block B's
  own average was computed but silently never used for anything - see
  Fixed below); the block with the LOWER average is processed first and
  gets first claim on the one shared headroom budget; each block can
  extend in BOTH directions, including toward the other block, but
  extending toward the other block is always capped so a full cooldown
  period (the same `split_min_gap_units` the split search itself enforces)
  remains between them - that gap is the entire reason the split exists,
  so neither block may eat into it from either side. The pricier block is
  processed second, with its own "toward the other block" limit based on
  the cheap block's now-settled (possibly already-extended) boundary, not
  its original search position. New attributes exposed for block B,
  mirroring block A's existing ones: `split_b_forward_extension_units`,
  `split_b_backward_extension_units`, `split_b_extension_units`,
  `split_b_effective_start_index`, `split_b_planned_duration_units` - the
  dashboard cards and the session-lock-in reservation for block B now both
  read the EXTENDED window (previously they only ever saw the raw,
  un-extended search position).

### Fixed
- **A chosen split's headroom calculation only ever counted block A's own
  base energy, silently dropping block B's share** (2026.10.11/.13) -
  `base_charge_kwh` used `effective_duration_units` (block A's duration
  alone) even though a split's two base blocks together always total the
  full required `charge_time_units`/`charge_kwh`. This overstated how
  much "spare" headroom was left for flat-block extension (sometimes by
  the device's entire base charge), which is what let 2026.10.13's
  backward-extension fix appear to work in ad hoc testing - the headroom
  it was riding was partly fictitious. Also silently affected
  `planned_charge_kwh`/`projected_end_soc` (the dashboard's own "→ NN%"
  readout) for every split session, which never counted block B's energy
  at all until now.
- **`is_split_chosen` could flip to `true` on pure floating-point noise
  when the split and single-block costs were actually tied** - most
  visible with a flat or strongly step-shaped price curve (easy to get
  from a fixed/uniform tariff block, and exactly what several of this
  project's own test scenarios use), where many different placements of
  the "overflow" duration cost exactly the same and summation order alone
  can tip one a few ULPs below the other. When that happened, the chosen
  window silently got TRUNCATED to the spurious split's block A duration
  instead of the full required window - a real, if rare, mis-sized
  charging window, not just a flat-block-extension quirk. Fixed with a
  1e-6 margin on the split-vs-single-block cost comparison (far below any
  price difference that could ever be a genuine saving). Found via this
  project's own regression scripts while verifying the change above -
  several of them use flat background prices and had been silently
  hitting this since 2026.10.11 without anyone noticing, because the
  pre-2026.10.13 code simply skipped flat-block extension outright
  whenever `is_split_chosen` was true, which happened to mask the
  truncation's main visible symptom.
- **`split_b_average_price` was computed but never actually exposed** as
  a sensor attribute (2026.10.11) - only read internally via the local
  Python variable, so it never reached the dashboard or `extra_state_attributes`
  at all.

## [2026.10.13] - 2026-10-23

### Fixed
- **Flat-block extension (2026.10.11 split-session work) no longer skips the
  backward direction when a split is chosen.** Spotted by looking at a real
  dashboard render: a flat/cheap price stretch sitting right before block
  A's own start wasn't being ridden into, even though nothing about it was
  risky. The original 2026.10.11 scoping turned the whole extension off for
  a chosen split, reasoning that extending could eat into the
  deliberately-priced-out gap before block B - true for the *forward*
  direction (extending past block A's own end, toward the gap/peak), but
  the *backward* direction (extending earlier, before block A's start)
  never touches that gap at all. Forward extension stays off for a split;
  backward extension now keeps its full headroom budget, exactly as it
  already does for a normal (non-split) plan. Verified with a dedicated
  regression case (a flat-priced stretch placed immediately before a
  chosen split's block A) confirming `charge_window_backward_extension_units
  > 0` while `charge_window_forward_extension_units` stays `0`, plus a
  re-run of the existing split/non-split simulations showing no change
  in their outcomes.
- **`houseboat-price-card`: block A's and block B's "Laden gepland <time>"
  labels could overlap/run into each other** on a split plan when the two
  charge windows land close together on the time axis relative to the
  card's width (common on a narrow/mobile dashboard). Block B's label now
  sits on its own row, 12px below block A's, whenever a split is in play
  (reserving a taller label area up front instead of trying to measure
  rendered text width at render time), so the two never collide regardless
  of card width or how close the two blocks are.

## [2026.10.12] - 2026-10-23

### Added
- **The dashboard cards now show block B of a split-session plan**
  (2026.10.11), instead of only ever showing block A and leaving the split
  itself invisible on the dashboard:
  - `houseboat-price-card`: draws a second highlighted bar and "Laden
    gepland <time>" label for block B's own reserved slot, alongside
    block A's - the same three-tier fallback as block A (locked session
    plan -> locked pending plan -> live search preview), just reading
    `charge_plan_b_*`/`pending_plan_b_*`/`split_b_start_index` +
    `split_b_duration_units` instead.
  - `houseboat-status-card`: the CHARGE tile gets a slim extra line
    ("dan <start>–<stop>") under block A's own progress bar whenever a
    block B is pending - no second progress bar (block B isn't running
    yet, so there'd be nothing live to show), just enough to make the
    pause-and-resume visible without cluttering the tile.
  - A normal, non-split plan is entirely unaffected: `splitBWindow()`
    returns null and neither card renders anything extra.

## [2026.10.11] - 2026-10-23

### Added
- **Split-session charging: a required charging block can now be split in
  two around an expensive price peak**, instead of always charging one
  contiguous block straight through it. Example from a real price curve:
  charging 12:15-16:30 (18 units), skipping the 16:45-20:45 peak, then
  resuming 21:00-23:45 (12 units) came out 15.8% cheaper overall (avg
  €0.0993/unit) than the best single contiguous block covering the same
  duration (avg €0.1178/unit, forced through the peak). The search always
  splits once it's cheaper - no extra savings threshold - subject to two
  hard floors: each half must be at least 1 hour (4 units), and the gap
  between the two halves must be at least one full cooldown period
  (`cooldown_minutes`), so block B is never due before the reconnect
  lock-out from block A's stop has actually cleared. Both floors, and
  "always split when cheaper", were explicit choices made when this was
  discussed and confirmed.
  - Only considered in the same case where the search would otherwise
    charge the full required duration as one block (the ceiling has
    already justified charging at all) - not below the SoC floor (that
    mode deliberately ignores price nuance) and not combined with
    price-trimming or the flat-block extension (different, separate
    shortening/extension mechanisms this isn't meant to interact with -
    a chosen split skips the flat-block extension outright, since
    extending block A could eat into the deliberately-priced-out gap).
  - Block A's stop (reaching its own planned duration) is a deliberate
    pause, not the end of the plan - it fires a new `split_pause`
    notification reason (distinct from "geplande laadtijd verstreken")
    and, unlike a normal stop, isn't held back by a full-charge/
    calibration cycle's balance-confirmation guard (that guard protects
    against ending the *whole* plan before balance is confirmed - a
    split's pause isn't that, since block B resumes it). Block B's own
    completion is entirely ordinary once its reservation is consumed,
    including that same calibration/balance guard where it applies -
    confirmed with a simulated calibration cycle where block B correctly
    kept charging well past its own nominal duration, waiting for
    balance to settle, rather than stopping on duration alone.
  - Block B's reserved slot is decided once (alongside block A, when
    that plan locks in) and held fixed - including across a Home
    Assistant restart - through block A's charging and the pause after
    it, rather than being re-searched fresh every cycle during the gap
    (which has no notion of "resume the second half of an already-
    committed split" and could easily land on something else entirely
    once the peak itself has come and gone).

### Fixed
- **Session lock-in could commit to a different duration (and, in
  principle, start) than what had actually been pending**, on the one
  cycle a plan actually starts charging. The previous cycle's pending
  values are cleared (by design) before lock-in runs that same cycle, so
  lock-in fell back to a fresh recompute instead - usually harmless for
  the *start* position (by the time "now" reaches it, a fresh search
  naturally agrees), but not for *duration* whenever the search itself is
  position-dependent (price-trim, and now a chosen split): a single
  15-minute step can shift which partition looks optimal, so locking in
  with a fresh recompute could commit to a visibly different duration
  than the one actually pending and acted on a moment earlier - first
  seen as a chosen split committing 16 units instead of the 10 that had
  just been decided and started on. Lock-in now reads the actual
  previously-pending value (from persisted store) instead of
  re-deriving it fresh at the lock-in cycle itself.

## [2026.10.10] - 2026-10-23

### Fixed
- **The price-ceiling window search could pick a more expensive window
  while a cheaper one sat earlier in the exact same horizon.** Each
  candidate start position is checked against its own SoC-projected
  ceiling, which loosens further out (more "urgency" assumed by then) -
  so a genuinely cheaper window early in the day could fail its own
  (stricter) ceiling and get skipped, while a pricier window later on,
  where the ceiling had since loosened, passed and got used instead.
  Confirmed with a real example: a 7.25h window at 10:45 averaging
  €0.1115 was rejected (ceiling €0.0997 at that position), while the
  session ended up starting at 16:45 instead, averaging a higher €0.1177
  (ceiling €0.1196 there) - even though €0.1115 was plainly the cheaper
  option and was sitting right there in the same search. Once *any*
  position's ceiling is satisfied anywhere in the horizon - i.e. charging
  at roughly that price is justified at all - the search now uses the
  outright cheapest full-duration window in the horizon instead of
  whichever one happened to be first to individually clear its own,
  position-dependent bar. The ceiling itself still fully decides *whether*
  to accept charging at all (that part is unchanged); it just no longer
  also decides *which* window, once it's decided yes.

## [2026.10.9] - 2026-10-20

### Fixed
- **A locked charge plan or pending plan that was still live past local
  midnight showed a wildly wrong remaining time and stop time - "22 hours
  left" right before it should have finished, a stop time stuck showing
  "tomorrow afternoon", or the remaining time briefly jumping UP instead
  of down.** `interval_start_unit` (everything "now"-relative is built
  from it) resets to a small number every local midnight, but
  `charge_plan_start_unit`/`pending_plan_start_unit`, once locked, were
  carried forward across cycles completely unchanged - so once the real
  clock crossed midnight while one was still active, it was being
  compared against a different day's frame than the one it was set in,
  with no adjustment. Each is now paired with its own reference date
  (`charge_plan_reference_date`/`pending_plan_reference_date`, both new,
  persisted attributes) and rebased by a whole number of days on every
  read, so the comparison stays correct no matter how many midnights a
  locked plan lives through - including a session that (as of 2026.10.7)
  can legitimately span more than a day.
- `start_charge_time`/`stop_charge_time` only ever handled "today" or
  "tomorrow" (anything else produced a nonsensical hour). They're now
  genuinely day-aware: today, "Morgen" for tomorrow, and an actual
  `dd-mm` date for anything further out or already in the past.

## [2026.10.8] - 2026-10-19

### Added
- **A second, lower session cap for when the battery is genuinely low.**
  Two new `number` entities:
  - *Session energy cap - SoC below floor* (default 10h) is used instead
    of the existing *Session energy cap* (now labelled *- SoC above
    floor*, unchanged, still default 30h) whenever the battery is below
    the existing *Price-ceiling SoC floor* setting (default 40%) -
    re-evaluated every cycle, not latched. This lets the two be tuned
    independently: comfortably larger above the floor, short on purpose
    below it.
  - *Search horizon - SoC below floor* (default 8h) caps how far ahead
    the price search is allowed to look while below the floor - or less,
    if the battery would hit `low_battery_percentage` sooner than that
    (same `units_left` calculation removed from the general-purpose
    horizon in 2026.10.5, reintroduced here scoped to this one case).
  - Below the floor, the average-price ceiling relaxation
    (`price_limited_start_index`/the price-trim search) is skipped
    entirely - deliberately: that mechanism exists to patiently trade a
    longer wait for a cheaper average price, which is the opposite of
    the point here. The plain cheapest full-duration window within the
    short horizon is used instead.
  - The flat-block extension is unchanged below the floor - a genuinely
    flat/cheap stretch can still extend a session past this new, shorter
    cap, same as it can above the floor.
  - At/above the floor, nothing changes: the existing cap, full horizon,
    and price-ceiling relaxation all behave exactly as before.

## [2026.10.7] - 2026-10-19

### Fixed
- **The flat-block extension was no longer allowed to exceed the session
  cap - that was wrong.** 2026.10.6 bounded the extension's headroom to
  the session-capped `charge_kwh`, on the mistaken assumption that
  exceeding the cap was itself the bug. It isn't: the whole point of the
  flat-block extension is that when prices stay flat/cheap for an
  extended stretch, charging more right now - rather than waiting for
  another day's separately-capped session - is the efficient thing to
  do. Headroom is measured again against the remaining gap to the SoC
  target, as it was before 2026.10.6, not against the session cap. The
  session cap still fully governs the *base* window the search picks
  (so a low battery still doesn't force one huge session trying to hit
  90%/100% in a single day); it's only the opportunistic extension on
  top of that base window - which only grows into neighbouring
  similarly-priced units in the first place - that's allowed to push
  past it. One genuine refinement survives from 2026.10.6: headroom is
  measured from what the base window *actually* delivers (which can be
  slightly less than `charge_kwh` when price-trimming shortened it),
  not from `charge_kwh` directly - that part was a real, if minor,
  correctness improvement.

## [2026.10.6] - 2026-10-18

### Fixed
- **A flat/uniformly-cheap stretch in the price table could blow straight
  through the Session energy cap.** The forward/backward "flat-block
  extension" (which opportunistically widens the charge window into
  neighbouring similarly-priced units) computed its available headroom
  against the full gap to the SoC target, not against the session cap -
  so once the chosen window sat inside a long flat-priced block, it kept
  extending into it well past what the session cap was supposed to
  allow (confirmed with a synthetic 10-hour flat block: a 10h session
  cap still produced a planned 10-hour, 15.68 kWh session). It now
  extends only to close the gap between what the (possibly
  price-trimmed) base window already delivers and the already-decided,
  session-capped `charge_kwh` - the same 10h-cap scenario now stays at
  the capped 4.7 kWh. A real voyage deadline (`is_voyage_charge_forced`)
  is unaffected - that path was never capped and still extends toward
  the full target, as it must.

## [2026.10.5] - 2026-10-18

### Fixed
- **The cheapest-window search could latch onto a misleadingly cheap
  sliver instead of a genuinely well-priced placement.**
  `interval_price[idx:idx+duration]` silently truncates near the end of
  the price data instead of failing, so a tiny 1-2 unit window right at
  the edge of the search horizon was being compared, average-for-average,
  against real full-length placements - and, being an average of only its
  very cheapest couple of units, usually "won" even though it didn't
  represent an actual placement for a session that needs `duration` units
  of charging. Both search passes (the plain cheapest window and the
  price-ceiling-filtered one) now require a full-length window.
- **The search horizon no longer shrinks just because the battery is
  below `soc_floor_percent`.** It used to stop looking ahead at
  `units_left` (time until `usable_energy` hits `low_battery_percentage`)
  - meaning a battery that was simply below the 40%-ish comfort zone, but
  nowhere near truly critical, gave up on finding a cheaper price further
  out and grabbed whatever was "good enough" nearby. The horizon is now
  everything the price sensor currently knows (today + tomorrow, once
  published); the existing price-ceiling relaxation (which already eases
  the acceptable price as the projected SoC nears `soc_floor_percent`)
  is what keeps this safe - it still picks up a nearby acceptable window
  well before `low_battery_percentage` is actually at risk.

Together, these two fixes mean a low-battery charge no longer forces one
long session dragged across both a cheap and an expensive period - it
finds the real cheapest reasonably-sized window instead. For spreading a
big catch-up charge (e.g. after a calibration cycle) across several
*separate*, shorter sessions over several days rather than one long one,
lower the existing **Session energy cap (hours of avg load)** number
(default 30h) - a smaller session is much more likely to fit entirely
inside a single day's cheap window, and the planner will naturally need
more days to close the same gap.

## [2026.10.4] - 2026-10-16

### Added
- **"Auto-trigger connect/disconnect scripts" switch.** A new `switch`
  entity turns calling the configured aan/afkoppel scripts (and sending
  their notification) on or off, without having to clear the script
  fields in Reconfigure. Defaults to on, so existing installs keep
  working exactly as before. Everything else (system_status, the
  calculation itself) keeps running as normal while it's off - only the
  script call and its notification are skipped.

### Changed
- `.github/workflows/validate.yaml` no longer runs the HACS default-list
  validation job (license/topics/brand-asset checks) - those only matter
  for submitting this repo to the public HACS store, not for installing
  it as a "Custom repository", which was producing a permanently red
  check for no actionable reason. Hassfest validation is unaffected.

## [2026.10.3] - 2026-10-16

### Added
- **Aan-/afkoppel-scripts and notifications.** Two new optional fields in
  the config flow (and Reconfigure) let you pick a script to run when
  shore power should connect, and one for when it should disconnect, plus
  one or more `notify.*` targets to message when either happens. Neither
  script needs to know *why* it was called - it just connects or
  disconnects; the integration sends a separate notification (title
  "Walstroom - Aankoppelen"/"Walstroom - Afkoppelen", message starting
  with "Aankoppelen:"/"Afkoppelen:") with the actual reason. All three
  fields are optional - leaving them unset just means no script is
  called and nothing is notified, everything else is unaffected.
- The scripts fire on the exact cycle `system_status` enters "Start
  charge"/"100% mode" (connect) or "Stop charge" (disconnect), not
  continuously while it stays there. Because shore power physically
  connects on its own for safety the moment the cable is plugged in
  (independent of these scripts), this can go straight to "Stop charge"
  with no prior "Start charge" at all - e.g. plugging in with no charge
  need - and that's by design: the disconnect script is exactly what
  undoes an unwanted automatic connection.
- 10 reasons are recognised: force-100% override, negative price, a
  pending departure, vacation mode below its floor, a planned cheap
  window, critical SoC (connect); the vacation target, the unplanned
  target, a completed/balanced session, and an elapsed planned duration
  (disconnect).

## [2026.10.2] - 2026-10-16

### Added
- **Day-based vacation departure target.** A new `number` entity,
  *Vacation departure runway (days)* (default 15, whole days), replaces the
  fixed 90% vacation ceiling with a dynamic target: in vacation mode the
  system now aims to have that many days of usable energy (above the
  low-battery floor) available at departure time, converted to a
  percentage from your battery size and average load. The default (15)
  is deliberately large enough to always saturate at 100%, so setting a
  lower, limited target is an opt-in - the integration never limits
  charging on its own.
- A second new `number` entity, *Vacation departure buffer* (default 2h),
  is added on top: charging still finishes that many hours before the
  actual departure time even with a lower target, with a little extra
  energy bought upfront to cover consumption during that buffer window.
- The existing *Vacation charge floor/ceiling* settings now configure the
  WIDTH of the start/stop band (20 points by default) rather than two
  fixed percentages - in vacation mode the ceiling is the new dynamic
  target and the floor trails it by that same width, so the 20-point
  margin still applies however the target is set.
- The runway-days number automatically resets to its default (15, i.e.
  "just keep it full") the moment shore power becomes unavailable while
  no departure is pending - so a limited target set for one trip never
  silently carries over and under-charges the battery afterwards.

## [2026.10.1] - 2026-10-16

### Fixed
- **Reconfigure/Options crashed with "Config flow could not be loaded: 500
  Internal Server Error".** The options flow set `self.config_entry`
  manually in `__init__`, the pattern every HA integration used for years -
  recent Home Assistant Core versions provide it automatically and treat it
  as read-only, so setting it themselves now throws. Removed; the base
  class supplies it.
- **A sensor going `unavailable`/`unknown` (a brief dropout, a reboot, an
  integration reload) was silently read as `0`** and fed straight into the
  calculation - a battery SoC sensor blip could make the whole system
  briefly believe the battery was at 0%, forcing a "critical SoC" charge
  decision, and a momentary cell-voltage dropout made `is_cell_balanced`
  look `true` (both readings defaulting to the same 0, "balanced" by
  coincidence) instead of reflecting reality. The coordinator now checks
  every required source entity before computing anything; if any of them
  is missing, `unavailable` or `unknown`, the whole update is skipped (the
  status sensor goes `unavailable` until the source recovers, same as any
  other HA integration whose source drops out) instead of quietly
  continuing on fabricated zeros. `switch.walstroom_l`'s own `unavailable`
  state is unaffected - that one is how `is_grid_unavailable` is detected
  in the first place, not an error.

## [2026.10.0] - 2026-10-09

### Added
- First working version: a full Python port of the original
  `sensor.ess_charge_manager` trigger-based template sensor into a
  configurable, HACS-installable integration.
- Config flow for every external entity the original hardcoded (battery
  SoC/voltage/cell-voltage sensors, price sensor, 14-day average price,
  shore power, average load, requested shore power, departure countdown,
  low-battery floor, vacation mode, force-100% override, grid switch).
- `number` entities for every tunable threshold (battery size, charger
  efficiency, SoC floor/ceiling, vacation band, flat-block margin/
  tolerance, calibration interval, balance voltage/tolerance/settle time,
  cooldown duration/SoC guard, voyage timing buffers, unplanned-session
  buffer, session energy cap, and the power thresholds).
- Main status sensor (state = the original's `system_status` values) plus
  standalone value sensors for the figures most useful on their own.
- The original `custom:houseboat-price-card` / `custom:houseboat-status-
  card` dashboard cards, bundled and auto-registered as a Lovelace
  resource on setup.
