"""Constants for the Houseboat Charge Manager integration.

Ported from a hand-written Home Assistant trigger-based template sensor
(``sensor.ess_charge_manager``) into a configurable, HACS-installable
custom integration. Every external entity the original sensor hardcoded is
now picked in the config flow (CONF_* below); every tunable threshold the
original sensor hardcoded as a bare number in a Jinja template is now a
``number`` entity (NUM_* below) that can be adjusted from the UI without
editing YAML.
"""
from __future__ import annotations

DOMAIN = "houseboat_charge_manager"
DEFAULT_NAME = "Houseboat Charge Manager"

PLATFORMS = ["number", "sensor", "switch"]

UPDATE_INTERVAL_SECONDS = 15

STORAGE_VERSION = 1
STORAGE_KEY_SUFFIX = "_houseboat_charge_manager_state"

CONF_NAME = "name"

# ---------------------------------------------------------------------------
# Config entry keys - external entities (picked once in the config flow,
# editable later via Configure). These replace every hardcoded entity_id in
# the original sensor's Jinja templates.
# ---------------------------------------------------------------------------
CONF_BATTERY_SOC_ENTITY = "battery_soc_entity"
CONF_BATTERY_VOLTAGE_ENTITY = "battery_voltage_entity"
CONF_CELL_MAX_VOLTAGE_ENTITY = "cell_max_voltage_entity"
CONF_CELL_MIN_VOLTAGE_ENTITY = "cell_min_voltage_entity"

# A Nordpool-style sensor whose state is the current price and whose
# `today` / `tomorrow` attributes are the 15-minute (or hourly) price
# arrays for the day - matches sensor.nordpool_kwh_nl_eur_3_10_0 from the
# original setup. Used for both is_price_negative and the price arrays, so
# the original's separate sensor.stroomprijs_huidig helper is no longer
# needed.
CONF_PRICE_ENTITY = "price_entity"
# A 14-day rolling average price sensor (e.g. a Home Assistant statistics
# helper) - the basis of the dynamic price ceiling. Kept external rather
# than computed internally, same as the original.
CONF_PRICE_14D_AVERAGE_ENTITY = "price_14d_average_entity"

CONF_SHORE_POWER_ENTITY = "shore_power_entity"
CONF_AVG_LOAD_ENTITY = "avg_load_entity"
CONF_WALSTROOM_REQUESTED_ENTITY = "walstroom_requested_entity"
CONF_START_VOYAGE_ENTITY = "start_voyage_entity"
CONF_LOW_BATTERY_PERCENTAGE_ENTITY = "low_battery_percentage_entity"
CONF_VACATION_MODE_ENTITY = "vacation_mode_entity"
CONF_FORCE_FULL_CHARGE_ENTITY = "force_full_charge_entity"
# The physical shore-power relay/switch - watched purely for 'unavailable'
# (grid physically absent), same as the original's is_grid_unavailable.
CONF_GRID_SWITCH_ENTITY = "grid_switch_entity"

# ---------------------------------------------------------------------------
# Config entry keys - optional aan/afkoppel scripts + notification targets.
# Unlike the entities above, these are NOT required: leaving them unset
# simply means the integration doesn't call a script or send a
# notification, everything else keeps working the same.
# ---------------------------------------------------------------------------
CONF_START_CHARGE_SCRIPT_ENTITY = "start_charge_script_entity"
CONF_STOP_CHARGE_SCRIPT_ENTITY = "stop_charge_script_entity"
CONF_NOTIFY_TARGETS = "notify_targets"

# jeroen.nl price-forecast client (2026.12, optional). A plain on/off
# checkbox (2026.12.1 - Timo: "Kunnen we niet een vinkje maken die ik
# aanklik en de integratie doet de rest?") rather than a text field asking
# for a contact link: the User-Agent jeroen.nl asked for
# (JEROEN_CONTACT_URL below) is this project's own public GitHub repo -
# already public (it's manifest.json's own "documentation" URL) and a
# perfectly standard "+<link>" self-identifier, so there's nothing for the
# user to type. Off by default: no polling, no forecast_rows ever reach
# logic.compute(), nothing else changes - same "leaving it off just means
# that part doesn't run" pattern as the aan/afkoppel scripts above.
CONF_JEROEN_FORECAST_ENABLED = "jeroen_forecast_enabled"
DEFAULT_JEROEN_FORECAST_ENABLED = False

# This program's own identifier for jeroen.nl's User-Agent requirement
# (distinct from ESS Manager's own, separately-approved one) -
# "<naam>/<versie> (+<link>)". Fixed, not user-configurable: it's just this
# repo's own public URL, the same one manifest.json already publishes as
# "documentation".
JEROEN_CONTACT_URL = "https://github.com/MisterX-RC/houseboat-charge-manager"

# Unique-id suffix for the switch (switch.py) that turns calling the
# aan/afkoppel scripts (and their notification) on or off without having
# to clear the script fields in Reconfigure. Defaults to on, so existing
# installs keep their current behaviour until the user flips it.
SWITCH_AUTO_TRIGGER_SCRIPTS = "auto_trigger_scripts"
DEFAULT_AUTO_TRIGGER_SCRIPTS = True

REQUIRED_ENTITY_KEYS = (
    CONF_BATTERY_SOC_ENTITY,
    CONF_BATTERY_VOLTAGE_ENTITY,
    CONF_CELL_MAX_VOLTAGE_ENTITY,
    CONF_CELL_MIN_VOLTAGE_ENTITY,
    CONF_PRICE_ENTITY,
    CONF_PRICE_14D_AVERAGE_ENTITY,
    CONF_SHORE_POWER_ENTITY,
    CONF_AVG_LOAD_ENTITY,
    CONF_WALSTROOM_REQUESTED_ENTITY,
    CONF_START_VOYAGE_ENTITY,
    CONF_LOW_BATTERY_PERCENTAGE_ENTITY,
    CONF_VACATION_MODE_ENTITY,
    CONF_FORCE_FULL_CHARGE_ENTITY,
    CONF_GRID_SWITCH_ENTITY,
)

# ---------------------------------------------------------------------------
# Tunables - exposed as `number` entities (number.py) rather than baked
# into Jinja, so they can be adjusted from the dashboard like any other
# Home Assistant entity. NUM_* is both the config-flow seed key and the
# entity's unique-id suffix. Defaults match the values hardcoded in the
# original sensor.
# ---------------------------------------------------------------------------
NUM_BATTERY_SIZE_KWH = "battery_size_kwh"
DEFAULT_BATTERY_SIZE_KWH = 36.0

NUM_CHARGER_EFFICIENCY_PERCENT = "charger_efficiency_percent"
DEFAULT_CHARGER_EFFICIENCY_PERCENT = 92.0

NUM_SOC_FLOOR_PERCENT = "soc_floor_percent"
DEFAULT_SOC_FLOOR_PERCENT = 40.0
NUM_SOC_CEILING_PERCENT = "soc_ceiling_percent"
DEFAULT_SOC_CEILING_PERCENT = 90.0

NUM_VACATION_FLOOR_PERCENT = "vacation_floor_percent"
DEFAULT_VACATION_FLOOR_PERCENT = 70.0
NUM_VACATION_CEILING_PERCENT = "vacation_ceiling_percent"
DEFAULT_VACATION_CEILING_PERCENT = 90.0

NUM_FLAT_BLOCK_MARGIN = "flat_block_price_margin"
DEFAULT_FLAT_BLOCK_MARGIN = 1.08
NUM_FLAT_BLOCK_TOLERANCE = "flat_block_price_tolerance"
DEFAULT_FLAT_BLOCK_TOLERANCE = 0.02

NUM_CALIBRATION_INTERVAL_DAYS = "calibration_interval_days"
DEFAULT_CALIBRATION_INTERVAL_DAYS = 30.0

NUM_BALANCE_VOLTAGE_THRESHOLD = "balance_voltage_threshold"
DEFAULT_BALANCE_VOLTAGE_THRESHOLD = 27.8
NUM_CELL_BALANCE_TOLERANCE = "cell_balance_tolerance_v"
DEFAULT_CELL_BALANCE_TOLERANCE = 0.02
NUM_BALANCE_SETTLE_MINUTES = "balance_settle_minutes"
DEFAULT_BALANCE_SETTLE_MINUTES = 60.0

NUM_COOLDOWN_MINUTES = "cooldown_minutes"
DEFAULT_COOLDOWN_MINUTES = 120.0
NUM_COOLDOWN_SOC_GUARD_PERCENT = "cooldown_soc_guard_percent"
DEFAULT_COOLDOWN_SOC_GUARD_PERCENT = 50.0

NUM_VOYAGE_IDLE_SETTLE_HOURS = "voyage_idle_settle_hours"
DEFAULT_VOYAGE_IDLE_SETTLE_HOURS = 3.0
NUM_VOYAGE_SETTLE_MARGIN_HOURS = "voyage_settle_margin_hours"
DEFAULT_VOYAGE_SETTLE_MARGIN_HOURS = 1.0
NUM_VOYAGE_APPROACH_BUFFER_HOURS = "voyage_approach_buffer_hours"
DEFAULT_VOYAGE_APPROACH_BUFFER_HOURS = 2.0
NUM_VOYAGE_POST_DEADLINE_HOLD_HOURS = "voyage_post_deadline_hold_hours"
DEFAULT_VOYAGE_POST_DEADLINE_HOLD_HOURS = 2.0

NUM_UNPLANNED_TARGET_BUFFER_PERCENT = "unplanned_target_buffer_percent"
DEFAULT_UNPLANNED_TARGET_BUFFER_PERCENT = 10.0

NUM_SESSION_CAP_HOURS = "session_cap_hours"
DEFAULT_SESSION_CAP_HOURS = 30.0

# Separate, smaller session cap used only while the battery is below the
# "Price-ceiling SoC floor" (soc_floor_percent, default 40%) - deliberately
# its own tunable (not just session_cap_hours again) so the two can be set
# independently: a comfortably larger cap above the floor, and a shorter
# one below it to guarantee several short charging blocks instead of one
# long one when the battery is genuinely getting low.
NUM_SESSION_CAP_LOW_SOC_HOURS = "session_cap_low_soc_hours"
DEFAULT_SESSION_CAP_LOW_SOC_HOURS = 10.0

# Below the SoC floor, the window search doesn't roam the full price
# horizon - it's capped at this many hours (or at units_left, i.e. time
# until low_battery_percentage, if that's sooner) so it can't wait out a
# long stretch for a cheaper price while genuinely running low.
NUM_LOW_SOC_SEARCH_HORIZON_HOURS = "low_soc_search_horizon_hours"
DEFAULT_LOW_SOC_SEARCH_HORIZON_HOURS = 8.0

NUM_CALIBRATION_GRID_BUFFER_MINUTES = "calibration_grid_buffer_minutes"
DEFAULT_CALIBRATION_GRID_BUFFER_MINUTES = 120.0

NUM_HAS_CHARGE_NEED_THRESHOLD_KWH = "has_charge_need_threshold_kwh"
DEFAULT_HAS_CHARGE_NEED_THRESHOLD_KWH = 2.0

NUM_IS_CHARGING_THRESHOLD_W = "is_charging_threshold_w"
DEFAULT_IS_CHARGING_THRESHOLD_W = 200.0
NUM_IS_DRAWING_ANY_POWER_THRESHOLD_W = "is_drawing_any_power_threshold_w"
DEFAULT_IS_DRAWING_ANY_POWER_THRESHOLD_W = 100.0
NUM_HIGH_SHORE_LOAD_THRESHOLD_W = "high_shore_load_threshold_w"
DEFAULT_HIGH_SHORE_LOAD_THRESHOLD_W = 500.0

# How negative the live price must be before opportunistic charging kicks
# in (is_price_negative, REASON_PRICE_NEGATIVE). Was a hardcoded "< 0.0" -
# 2026.10.25: with a flat 0.0 threshold, charging would start/keep running
# on any price that dipped even a fraction of a cent below zero, which is
# noise-prone (price feeds can wobble a few tenths of a cent around zero).
# Default moved to -0.05 €/kWh so a real, worthwhile negative price is
# required before it overrides the normal plan/stop conditions.
NUM_PRICE_NEGATIVE_THRESHOLD = "price_negative_threshold"
DEFAULT_PRICE_NEGATIVE_THRESHOLD = -0.05

NUM_SOC_CRITICAL_PERCENT = "soc_critical_percent"
DEFAULT_SOC_CRITICAL_PERCENT = 40.0

# 2026.11.6: during a full-charge (calibration/balance) cycle the price
# ceiling is no longer SoC-dependent - the SoC formula drops to 0 at
# soc_ceiling_percent, which made a 100 % charge practically impossible
# unless prices went to zero. Instead: a FIXED ceiling of the 14-day
# average price plus this margin (default +10 %).
NUM_FULL_CHARGE_PRICE_MARGIN_PERCENT = "full_charge_price_margin_percent"
DEFAULT_FULL_CHARGE_PRICE_MARGIN_PERCENT = 10.0

# In vacation mode, how many days of usable energy (above the low-battery
# floor) should be available at departure time. Replaces the fixed 90%
# vacation ceiling with a dynamic target; the default (15) is deliberately
# large enough to saturate at 100% for any realistic load/battery size, so
# "limited" vacation charging is an opt-in the user dials down themselves.
NUM_VACATION_DEPARTURE_TARGET_DAYS = "vacation_departure_target_days"
DEFAULT_VACATION_DEPARTURE_TARGET_DAYS = 15.0

# Extra hours before the actual departure time that charging must be
# finished, kept as spare buffer for unexpected consumption during
# charging. Inflates the day-based target by that many hours' worth of
# load, and shifts the voyage charge-by deadline earlier by the same
# amount (vacation mode only - deliberately separate from
# voyage_settle_margin_hours, which still applies to the non-vacation
# voyage-timing path unchanged).
NUM_VACATION_DEPARTURE_BUFFER_HOURS = "vacation_departure_buffer_hours"
DEFAULT_VACATION_DEPARTURE_BUFFER_HOURS = 2.0

# ---------------------------------------------------------------------------
# jeroen.nl price-forecast tunables (2026.12, optional - only used while
# CONF_JEROEN_FORECAST_ENABLED is on and a fresh-enough forecast is
# available; see logic.py's "JEROEN.NL FORECAST" section).
# ---------------------------------------------------------------------------
# How much cheaper (EUR/kWh) a forecasted moment must be than what's
# available right now, within the known (today/tomorrow) horizon, before
# the planner holds off reserving a window and waits for it instead.
# Default 0.01 (1 ct/kWh) matches jeroen.nl's own documented rule for this.
NUM_FORECAST_WAIT_THRESHOLD = "forecast_wait_threshold"
DEFAULT_FORECAST_WAIT_THRESHOLD = 0.01

# How many days of jeroen.nl's forecast (it supplies up to 7) are actually
# used - further out, forecast quality drops, so this is deliberately less
# than the full 7 by default.
NUM_FORECAST_HORIZON_DAYS = "forecast_horizon_days"
DEFAULT_FORECAST_HORIZON_DAYS = 4.0

# A forecasted quarter counts as part of "a high price block" when its
# price is more than this percentage above the 14-day average - a stable,
# SoC-independent yardstick (deliberately NOT the SoC-dependent price
# ceiling, which shifts as the battery charges/drains and would make a
# multi-day-ahead peak a moving target).
NUM_FORECAST_PEAK_PRICE_MARGIN_PERCENT = "forecast_peak_price_margin_percent"
DEFAULT_FORECAST_PEAK_PRICE_MARGIN_PERCENT = 20.0

# A high-price stretch shorter than this is treated as noise, not a real
# "block" worth charging extra ahead of.
NUM_FORECAST_PEAK_MIN_HOURS = "forecast_peak_min_hours"
DEFAULT_FORECAST_PEAK_MIN_HOURS = 1.0

# Extra safety margin added on top of the bare energy needed to survive a
# forecasted high-price block (same idea as the unplanned-session buffer).
NUM_FORECAST_SURVIVAL_BUFFER_PERCENT = "forecast_survival_buffer_percent"
DEFAULT_FORECAST_SURVIVAL_BUFFER_PERCENT = 10.0

# How far back from a forecasted high-price block's START the "assume no
# further charging happens before it" projection looks. A peak days away
# is normally bridged by ordinary day-to-day cheap-window charging in the
# meantime (the days BEFORE the peak aren't part of it) - without this cap
# a distant peak would be judged as if the battery only ever drains from
# right now, which flags harmless everyday price bumps and far-off peaks
# as a survival risk. A SUSTAINED high-price stretch (no cheap window to
# recharge during it) is still caught: the cap only shortens how far back
# the projection looks, it never shortens the peak block itself.
NUM_FORECAST_NO_CHARGE_ASSUMPTION_HOURS = "forecast_no_charge_assumption_hours"
DEFAULT_FORECAST_NO_CHARGE_ASSUMPTION_HOURS = 36.0

# A forecast older than this (hours since jeroen.nl's own
# forecast_made_at_utc) is ignored entirely - mirrors jeroen.nl's own
# documented staleness rule.
NUM_FORECAST_MAX_AGE_HOURS = "forecast_max_age_hours"
DEFAULT_FORECAST_MAX_AGE_HOURS = 30.0

# (key, default, unit, min, max, step, icon, category, name)
NUMBER_DEFINITIONS: tuple[tuple, ...] = (
    (NUM_BATTERY_SIZE_KWH, DEFAULT_BATTERY_SIZE_KWH, "kWh", 1, 500, 0.5, "mdi:battery-high", "Battery pack size"),
    (NUM_CHARGER_EFFICIENCY_PERCENT, DEFAULT_CHARGER_EFFICIENCY_PERCENT, "%", 50, 100, 0.5, "mdi:transmission-tower", "Charger efficiency"),
    (NUM_SOC_FLOOR_PERCENT, DEFAULT_SOC_FLOOR_PERCENT, "%", 0, 100, 1, "mdi:battery-low", "Price-ceiling SoC floor"),
    (NUM_SOC_CEILING_PERCENT, DEFAULT_SOC_CEILING_PERCENT, "%", 0, 100, 1, "mdi:battery-high", "Price-ceiling SoC ceiling / normal charge target"),
    (NUM_VACATION_FLOOR_PERCENT, DEFAULT_VACATION_FLOOR_PERCENT, "%", 0, 100, 1, "mdi:beach", "Vacation charge floor"),
    (NUM_VACATION_CEILING_PERCENT, DEFAULT_VACATION_CEILING_PERCENT, "%", 0, 100, 1, "mdi:beach", "Vacation charge ceiling"),
    (NUM_FLAT_BLOCK_MARGIN, DEFAULT_FLAT_BLOCK_MARGIN, None, 1.0, 2.0, 0.01, "mdi:chart-timeline-variant", "Flat-block price margin"),
    (NUM_FLAT_BLOCK_TOLERANCE, DEFAULT_FLAT_BLOCK_TOLERANCE, "€/kWh", 0, 0.5, 0.005, "mdi:chart-timeline-variant", "Flat-block price tolerance"),
    (NUM_CALIBRATION_INTERVAL_DAYS, DEFAULT_CALIBRATION_INTERVAL_DAYS, "d", 1, 180, 1, "mdi:calendar-sync", "Calibration cycle interval"),
    (NUM_BALANCE_VOLTAGE_THRESHOLD, DEFAULT_BALANCE_VOLTAGE_THRESHOLD, "V", 0, 60, 0.1, "mdi:flash", "Full-voltage threshold"),
    (NUM_CELL_BALANCE_TOLERANCE, DEFAULT_CELL_BALANCE_TOLERANCE, "V", 0, 1, 0.005, "mdi:scale-balance", "Cell balance tolerance"),
    (NUM_BALANCE_SETTLE_MINUTES, DEFAULT_BALANCE_SETTLE_MINUTES, "min", 0, 600, 5, "mdi:timer-sand", "Balance settle time"),
    (NUM_COOLDOWN_MINUTES, DEFAULT_COOLDOWN_MINUTES, "min", 0, 600, 5, "mdi:timer-sand", "Cooldown duration"),
    (NUM_COOLDOWN_SOC_GUARD_PERCENT, DEFAULT_COOLDOWN_SOC_GUARD_PERCENT, "%", 0, 100, 1, "mdi:battery-alert", "Cooldown SoC guard"),
    (NUM_VOYAGE_IDLE_SETTLE_HOURS, DEFAULT_VOYAGE_IDLE_SETTLE_HOURS, "h", 0, 48, 0.5, "mdi:sail-boat", "Voyage idle settle time"),
    (NUM_VOYAGE_SETTLE_MARGIN_HOURS, DEFAULT_VOYAGE_SETTLE_MARGIN_HOURS, "h", 0, 12, 0.25, "mdi:sail-boat", "Voyage charge settle margin"),
    (NUM_VOYAGE_APPROACH_BUFFER_HOURS, DEFAULT_VOYAGE_APPROACH_BUFFER_HOURS, "h", 0, 24, 0.5, "mdi:sail-boat", "Voyage approach buffer"),
    (NUM_VOYAGE_POST_DEADLINE_HOLD_HOURS, DEFAULT_VOYAGE_POST_DEADLINE_HOLD_HOURS, "h", 0, 24, 0.5, "mdi:sail-boat", "Voyage post-deadline hold"),
    (NUM_UNPLANNED_TARGET_BUFFER_PERCENT, DEFAULT_UNPLANNED_TARGET_BUFFER_PERCENT, "%", 0, 50, 1, "mdi:shield-check", "Unplanned-session safety buffer"),
    (NUM_SESSION_CAP_HOURS, DEFAULT_SESSION_CAP_HOURS, "h", 1, 100, 1, "mdi:clock-outline", "Session energy cap - SoC above floor (hours of avg load)"),
    (NUM_SESSION_CAP_LOW_SOC_HOURS, DEFAULT_SESSION_CAP_LOW_SOC_HOURS, "h", 1, 100, 1, "mdi:clock-alert-outline", "Session energy cap - SoC below floor (hours of avg load)"),
    (NUM_LOW_SOC_SEARCH_HORIZON_HOURS, DEFAULT_LOW_SOC_SEARCH_HORIZON_HOURS, "h", 1, 48, 0.5, "mdi:magnify-scan", "Search horizon - SoC below floor"),
    (NUM_CALIBRATION_GRID_BUFFER_MINUTES, DEFAULT_CALIBRATION_GRID_BUFFER_MINUTES, "min", 0, 600, 5, "mdi:timer-sand", "Full-charge grid buffer"),
    (NUM_HAS_CHARGE_NEED_THRESHOLD_KWH, DEFAULT_HAS_CHARGE_NEED_THRESHOLD_KWH, "kWh", 0, 20, 0.1, "mdi:battery-charging", "Minimum charge need"),
    (NUM_IS_CHARGING_THRESHOLD_W, DEFAULT_IS_CHARGING_THRESHOLD_W, "W", 0, 5000, 10, "mdi:power-plug", "Charging-detected threshold"),
    (NUM_IS_DRAWING_ANY_POWER_THRESHOLD_W, DEFAULT_IS_DRAWING_ANY_POWER_THRESHOLD_W, "W", 0, 5000, 10, "mdi:power-plug-outline", "Any-draw-detected threshold"),
    (NUM_HIGH_SHORE_LOAD_THRESHOLD_W, DEFAULT_HIGH_SHORE_LOAD_THRESHOLD_W, "W", 0, 5000, 10, "mdi:power-plug", "High shore-load threshold"),
    (NUM_PRICE_NEGATIVE_THRESHOLD, DEFAULT_PRICE_NEGATIVE_THRESHOLD, "€/kWh", -1.0, 0, 0.01, "mdi:currency-eur", "Negative-price charging threshold"),
    (NUM_SOC_CRITICAL_PERCENT, DEFAULT_SOC_CRITICAL_PERCENT, "%", 0, 100, 1, "mdi:battery-alert", "Critical SoC threshold"),
    (NUM_FULL_CHARGE_PRICE_MARGIN_PERCENT, DEFAULT_FULL_CHARGE_PRICE_MARGIN_PERCENT, "%", 0, 100, 1, "mdi:battery-sync", "Full-charge price ceiling margin"),
    (NUM_VACATION_DEPARTURE_TARGET_DAYS, DEFAULT_VACATION_DEPARTURE_TARGET_DAYS, "d", 1, 15, 1, "mdi:calendar-clock", "Vacation departure runway (days)"),
    (NUM_VACATION_DEPARTURE_BUFFER_HOURS, DEFAULT_VACATION_DEPARTURE_BUFFER_HOURS, "h", 0, 12, 0.5, "mdi:timer-sand", "Vacation departure buffer"),
    (NUM_FORECAST_WAIT_THRESHOLD, DEFAULT_FORECAST_WAIT_THRESHOLD, "€/kWh", 0, 0.2, 0.001, "mdi:clock-alert-outline", "jeroen.nl: wait-for-cheaper threshold"),
    (NUM_FORECAST_HORIZON_DAYS, DEFAULT_FORECAST_HORIZON_DAYS, "d", 1, 7, 1, "mdi:calendar-range", "jeroen.nl: forecast horizon used"),
    (NUM_FORECAST_PEAK_PRICE_MARGIN_PERCENT, DEFAULT_FORECAST_PEAK_PRICE_MARGIN_PERCENT, "%", 0, 200, 5, "mdi:chart-bell-curve", "jeroen.nl: high-price block margin above 14d average"),
    (NUM_FORECAST_PEAK_MIN_HOURS, DEFAULT_FORECAST_PEAK_MIN_HOURS, "h", 0.25, 12, 0.25, "mdi:chart-bell-curve", "jeroen.nl: minimum high-price block length"),
    (NUM_FORECAST_SURVIVAL_BUFFER_PERCENT, DEFAULT_FORECAST_SURVIVAL_BUFFER_PERCENT, "%", 0, 50, 1, "mdi:shield-check", "jeroen.nl: peak-survival safety buffer"),
    (NUM_FORECAST_NO_CHARGE_ASSUMPTION_HOURS, DEFAULT_FORECAST_NO_CHARGE_ASSUMPTION_HOURS, "h", 1, 96, 1, "mdi:battery-clock", "jeroen.nl: peak-survival look-back window"),
    (NUM_FORECAST_MAX_AGE_HOURS, DEFAULT_FORECAST_MAX_AGE_HOURS, "h", 1, 72, 1, "mdi:clock-alert", "jeroen.nl: maximum forecast age"),
)

# system_status string values - kept identical to the original sensor so
# existing automations/dashboards that match on these strings keep working.
STATUS_STANDBY = "Standby"
STATUS_100_PERCENT_MODE = "100% mode"
STATUS_START_CHARGE = "Start charge"
STATUS_ACTIEF = "Actief"
STATUS_STOP_CHARGE = "Stop charge"
STATUS_COOLDOWN = "Cooldown"
STATUS_WAIT_FOR_START = "Wait for start"

# ---------------------------------------------------------------------------
# Aan-/afkoppel-script notifications - why charging was just started/
# stopped. REASON_* are machine keys set by logic.py's state machine;
# NOTIFICATION_MESSAGES maps each to the Dutch text that goes after
# "Aankoppelen:"/"Afkoppelen:" in the notification sent when the
# configured script fires (see coordinator.py).
# ---------------------------------------------------------------------------
REASON_FORCE_FULL_CHARGE = "force_full_charge"
REASON_PRICE_NEGATIVE = "price_negative"
REASON_VOYAGE_DEADLINE = "voyage_deadline"
REASON_VACATION_LOW_SOC = "vacation_low_soc"
REASON_PLANNED_WINDOW = "planned_window"
REASON_SOC_CRITICAL = "soc_critical"
REASON_VACATION_TARGET_REACHED = "vacation_target_reached"
REASON_UNPLANNED_TARGET_REACHED = "unplanned_target_reached"
REASON_CHARGE_COMPLETE = "charge_complete"
REASON_DURATION_ELAPSED = "duration_elapsed"
REASON_SPLIT_PAUSE = "split_pause"

NOTIFICATION_MESSAGES: dict[str, str] = {
    REASON_FORCE_FULL_CHARGE: "handmatige 100%-modus ingeschakeld",
    REASON_PRICE_NEGATIVE: "stroomprijs is negatief",
    REASON_VOYAGE_DEADLINE: "opladen voor de geplande vertrektijd",
    REASON_VACATION_LOW_SOC: "accu onder de vakantie-ondergrens",
    REASON_PLANNED_WINDOW: "geplande goedkope laadvenster begint",
    REASON_SOC_CRITICAL: "accu kritiek laag",
    REASON_VACATION_TARGET_REACHED: "vakantie-laaddoel bereikt",
    REASON_UNPLANNED_TARGET_REACHED: "laaddoel bereikt",
    REASON_CHARGE_COMPLETE: "laadsessie afgerond (vol en gebalanceerd)",
    REASON_DURATION_ELAPSED: "geplande laadtijd verstreken",
    REASON_SPLIT_PAUSE: "sessie gesplitst: pauze voor duurdere prijspiek, hervat automatisch op het geplande tijdstip",
}
