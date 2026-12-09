"""Privacy-safe cloud polling diagnostics without account or device identifiers."""
from __future__ import annotations

import time

from .const import poll_interval


async def async_get_config_entry_diagnostics(hass, config_entry):
    coordinator = config_entry.runtime_data
    now = time.monotonic()

    def age(when):
        return round(max(0, now - when), 1) if when is not None else None

    data = coordinator.data or {}
    return {
        "configured_poll_interval_seconds": poll_interval(config_entry.options),
        "last_request_succeeded": coordinator.last_update_success,
        "seconds_since_successful_response": age(coordinator.last_success_at),
        "seconds_since_observed_value_change": age(coordinator.last_change_at),
        "source_timestamp_verified": False,
        "device_count": len(data.get("devices", {})),
        "available_measurement_fields": sorted(
            key for key, value in data.get("values", {}).items() if value is not None
        ),
        "note": "Unchanged measurements are not proof of stale data. Cloud response time is not inverter sample time.",
    }
