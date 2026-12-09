"""Constants for Ecactus Energy (derived from Ecactus Ecos, Apache-2.0)."""
DOMAIN = "ecactusecos"
POLL_INTERVAL = 60
REQUEST_TIMEOUT = 7
MAX_ATTEMPTS = 4
UPDATE_TIMEOUT = 120
MAX_SAMPLE_GAP = 150
RAW_KEYS = ("batterySoc", "batteryPower", "epsPower", "gridPower", "homePower", "meterPower", "solarPower")
RAW_NAMES = {"batterySoc": "battery_soc", "batteryPower": "battery_power", "epsPower": "eps_power", "gridPower": "grid_power", "homePower": "home_power", "meterPower": "meter_power", "solarPower": "solar_power"}
DERIVED_KEYS = ("battery_charge_power", "battery_discharge_power", "grid_import_power", "grid_export_power")
ENERGY_SOURCES = {"solar_energy": "solarPower", "home_energy": "homePower", "eps_energy": "epsPower", "meter_energy": "meterPower", "battery_charge_energy": "battery_charge_power", "battery_discharge_energy": "battery_discharge_power", "grid_import_energy": "grid_import_power", "grid_export_energy": "grid_export_power"}

# A fresh installation exposes only the complete Energy dashboard profile.
ESSENTIAL_RAW = frozenset(("batterySoc", "batteryPower", "homePower", "meterPower", "solarPower"))
ESSENTIAL_ENERGY = frozenset(("solar_energy", "home_energy", "battery_charge_energy", "battery_discharge_energy", "grid_import_energy", "grid_export_energy"))
CONF_POLL_INTERVAL = "poll_interval"
CONF_MINIMAL_VIEW = "minimal_view"
POLL_INTERVALS = (30, 60, 120)
FAILURE_RETRY_AFTER = 120


def poll_interval(options):
    """Validate stored options; tolerate invalid old values safely."""
    try:
        interval = int(options.get(CONF_POLL_INTERVAL, POLL_INTERVAL))
    except (TypeError, ValueError):
        return POLL_INTERVAL
    return interval if interval in POLL_INTERVALS else POLL_INTERVAL
