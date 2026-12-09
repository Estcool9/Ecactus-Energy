"""Pure telemetry and energy math; no Home Assistant dependencies."""
from __future__ import annotations

import math
import re
from dataclasses import dataclass

RAW_KEYS = ("batterySoc", "batteryPower", "epsPower", "gridPower", "homePower", "meterPower", "solarPower")


def number(value):
    """Reject missing, boolean, infinite and invalid values, never substitute zero."""
    if isinstance(value, bool):
        return None
    try:
        result = float(value)
    except (ValueError, TypeError, OverflowError):
        return None
    return result if math.isfinite(result) else None


def normalize_measurements(devices):
    """Sum complete power samples; use the lowest SOC (cloud reports a fraction)."""
    values = {}
    per_device = {}
    for device_id, sample in devices.items():
        data = {}
        for key in RAW_KEYS:
            v = number(sample.get(key)) if isinstance(sample, dict) else None
            if key == "batterySoc":
                v = v * 100 if v is not None and 0 <= v <= 1 else None
            data[key] = v
        per_device[str(device_id)] = data
    for key in RAW_KEYS:
        samples = [data[key] for data in per_device.values()]
        values[key] = (min(samples) if key == "batterySoc" else sum(samples)) if samples and all(v is not None for v in samples) else None
    return values, per_device


def split_power(values):
    """Observed Ecos convention: battery positive=charge, meter negative=export."""
    battery = number(values.get("batteryPower"))
    meter = number(values.get("meterPower"))
    return {
        "battery_charge_power": max(0, battery) if battery is not None else None,
        "battery_discharge_power": max(0, -battery) if battery is not None else None,
        "grid_import_power": max(0, meter) if meter is not None else None,
        "grid_export_power": max(0, -meter) if meter is not None else None,
    }


def name_key(name):
    """Preserve the previous integration's entity object IDs."""
    first = re.sub(r"(.)([A-Z][a-z]+)", r"\1_\2", name)
    return re.sub(r"([a-z0-9])([A-Z])", r"\1_\2", first).lower()


def legacy_device_key(alias, raw_key):
    return f"{alias.lower()}{raw_key[0].upper()}{raw_key[1:]}"


@dataclass
class EnergyAccumulator:
    """Trapezoid estimate in kWh. Never extrapolate missing or stale intervals."""
    total: float = 0.0
    last_power: float | None = None
    last_time: float | None = None
    signed: bool = False

    def add(self, power, timestamp, max_gap=150):
        power = number(power)
        timestamp = number(timestamp)
        if power is None or timestamp is None:
            self.last_power = self.last_time = None
            return self.total
        if not self.signed:
            power = max(0.0, power)
        if self.last_time is not None and self.last_power is not None:
            dt = timestamp - self.last_time
            if 0 < dt <= max_gap:
                self.total += (self.last_power + power) / 2 * dt / 3_600_000
        self.last_power, self.last_time = power, timestamp
        return self.total
