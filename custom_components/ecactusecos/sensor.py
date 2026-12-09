"""Native power and energy entities with history-safe legacy compatibility."""
from __future__ import annotations

from decimal import Decimal, InvalidOperation
from hashlib import sha256

from homeassistant.components.sensor import SensorDeviceClass, SensorEntity, SensorStateClass, RestoreSensor
from homeassistant.const import CONF_ID, PERCENTAGE, UnitOfEnergy, UnitOfPower
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import (CONF_MINIMAL_VIEW, DERIVED_KEYS, DOMAIN, ENERGY_SOURCES, ESSENTIAL_ENERGY,
                    ESSENTIAL_RAW, MAX_SAMPLE_GAP, RAW_KEYS, RAW_NAMES, poll_interval)
from .energy import EnergyAccumulator, legacy_device_key, name_key, number


def _legacy_uid(account, key):
    return f"{DOMAIN}_{account}_{key}_rate"


def _linked_helpers(hass, raw_ids):
    """Detect existing power integration/template helpers; never delete or adopt them."""
    for entry in hass.config_entries.async_entries():
        if entry.domain not in ("integration", "template"):
            continue
        data = {**entry.data, **entry.options}
        if data.get("source") in raw_ids:
            return True
        state = data.get("state")
        if isinstance(state, str) and any(entity_id in state for entity_id in raw_ids):
            return True
    return False


async def async_setup_entry(hass, entry, async_add_entities):
    coordinator = entry.runtime_data
    registry = er.async_get(hass)
    account = entry.data[CONF_ID]
    entities = []
    raw_ids = set()
    for key in RAW_KEYS:
        uid = _legacy_uid(account, key)
        existing = registry.async_get_entity_id("sensor", DOMAIN, uid)
        if existing:
            raw_ids.add(existing)
        entities.append(PowerSensor(coordinator, entry, uid, f"{DOMAIN}_{RAW_NAMES[key]}", key))

    devices = coordinator.data["devices"]
    aliases = coordinator.data["aliases"]
    for device_id in devices:
        alias = aliases.get(device_id, "Inverter")
        for key in RAW_KEYS:
            legacy_key = legacy_device_key(alias, key)
            legacy_uid = _legacy_uid(account, legacy_key)
            existing = registry.async_get_entity_id("sensor", DOMAIN, legacy_uid)
            stable_uid = f"{DOMAIN}_{account}_device_{sha256(device_id.encode()).hexdigest()[:16]}_{key}"
            already_stable = registry.async_get_entity_id("sensor", DOMAIN, stable_uid)
            # Single-device sites get only aggregate entities unless they already have
            # per-device entities. Keep all existing IDs (including disabled ones).
            if not existing and not already_stable and len(devices) == 1:
                continue
            uid = legacy_uid if existing else stable_uid
            name = f"{DOMAIN}_{name_key(legacy_key)}"
            entities.append(PowerSensor(coordinator, entry, uid, name, key, device_id))

    # Existing helpers carry cumulative totals and statistic IDs; replacing them would
    # risk a discontinuity. Fresh installs (or legacy sites without helpers) get
    # built-in derived power and estimated energy sensors automatically.
    adopted = set(entry.data.get("adopted_helpers", ()))
    if entry.data.get("native_energy") or adopted or not _linked_helpers(hass, raw_ids):
        for key in DERIVED_KEYS:
            name = key.replace("_", " ").title() if key in adopted else f"{DOMAIN}_{key}"
            entities.append(PowerSensor(coordinator, entry, f"{DOMAIN}_{account}_{key}", name, key))
        for key, source in ENERGY_SOURCES.items():
            entities.append(EnergySensor(coordinator, entry, f"{DOMAIN}_{account}_{key}", key, source, adopted=key in adopted))
    # Minimal installs must not register unused entities at all. For an
    # existing installation, never silently remove registered auxiliaries:
    # automations and history may depend on them. Explicitly removed entities
    # will not be recreated in minimal mode.
    minimal = entry.options.get(CONF_MINIMAL_VIEW, True)
    selected = []
    for entity in entities:
        if not entity.essential:
            existing_id = registry.async_get_entity_id("sensor", DOMAIN, entity.unique_id)
            if minimal and not existing_id:
                continue
            if existing_id:
                registered = registry.async_get(existing_id)
                if registered and minimal and registered.hidden_by is None:
                    registry.async_update_entity(existing_id, hidden_by=er.RegistryEntryHider.INTEGRATION)
                elif registered and not minimal and registered.hidden_by == er.RegistryEntryHider.INTEGRATION:
                    registry.async_update_entity(existing_id, hidden_by=None)
        selected.append(entity)
    async_add_entities(selected)


class BaseSensor(CoordinatorEntity, SensorEntity):
    _attr_has_entity_name = False

    def __init__(self, coordinator, entry, uid, name):
        super().__init__(coordinator)
        self._attr_unique_id = uid
        self._attr_name = name
        self._attr_device_info = DeviceInfo(identifiers={(DOMAIN, entry.entry_id)}, name="Ecactus Energy", manufacturer="Ecactus / Weiheng")


class PowerSensor(BaseSensor):
    _attr_state_class = SensorStateClass.MEASUREMENT

    def __init__(self, coordinator, entry, uid, name, key, device_id=None):
        super().__init__(coordinator, entry, uid, name)
        self.key = key
        self.device_id = device_id
        self.essential = device_id is None and key in ESSENTIAL_RAW
        if key == "batterySoc":
            self._attr_device_class = SensorDeviceClass.BATTERY
            self._attr_native_unit_of_measurement = PERCENTAGE
        else:
            self._attr_device_class = SensorDeviceClass.POWER
            self._attr_native_unit_of_measurement = UnitOfPower.WATT

    @property
    def native_value(self):
        if self.device_id is not None:
            return self.coordinator.data["devices"].get(self.device_id, {}).get(self.key)
        return self.coordinator.data["values"].get(self.key)

    @property
    def available(self):
        return super().available and self.native_value is not None


class EnergySensor(CoordinatorEntity, RestoreSensor):
    """Monotonic estimated energy, restored from HA after reboot."""

    _attr_has_entity_name = False
    _attr_device_class = SensorDeviceClass.ENERGY
    _attr_native_unit_of_measurement = UnitOfEnergy.KILO_WATT_HOUR
    _attr_state_class = SensorStateClass.TOTAL_INCREASING
    _attr_suggested_display_precision = 3

    def __init__(self, coordinator, entry, uid, key, source, *, adopted=False):
        super().__init__(coordinator)
        self._attr_unique_id = uid
        self._attr_name = key.replace("_", " ").title() if adopted else f"{DOMAIN}_{key}"
        self._attr_device_info = DeviceInfo(identifiers={(DOMAIN, entry.entry_id)}, name="Ecactus Energy", manufacturer="Ecactus / Weiheng")
        self.source = source
        self.essential = key in ESSENTIAL_ENERGY
        self.max_gap = max(MAX_SAMPLE_GAP, poll_interval(getattr(entry, "options", {})) * 2.5)
        self.adopted = adopted
        self._ready = False
        self._baseline = Decimal(0)
        self.accumulator = EnergyAccumulator(signed=key == "meter_energy")
        if adopted or self.accumulator.signed:
            # Keep the original helper's state class (signed meter can decrease).
            self._attr_state_class = SensorStateClass.TOTAL

    @property
    def native_value(self):
        return self._baseline + Decimal(str(self.accumulator.total)) if self._ready else None

    @property
    def available(self):
        return self._ready and super().available and self.coordinator.data["values"].get(self.source) is not None

    async def async_added_to_hass(self):
        await super().async_added_to_hass()
        previous = await self.async_get_last_sensor_data()
        self._restore_baseline(previous)
        if self._ready:
            self._sample()

    def _restore_baseline(self, previous):
        """Keep exact Decimal totals when moving an existing Integration helper."""
        if previous is not None and previous.native_unit_of_measurement == UnitOfEnergy.KILO_WATT_HOUR:
            try:
                value = Decimal(str(previous.native_value))
                if value.is_finite() and (self.accumulator.signed or value >= 0):
                    self._baseline = value
                    self._ready = True
                    return
            except (InvalidOperation, ValueError, TypeError):
                pass
        # Missing restore data must not fabricate a zero for a migrated counter.
        self._ready = not self.adopted

    def _sample(self):
        if not self._ready:
            return
        data = self.coordinator.data
        power = data["values"].get(self.source) if self.coordinator.last_update_success else None
        self.accumulator.add(power, data["timestamp"], self.max_gap)

    def _handle_coordinator_update(self):
        self._sample()
        self.async_write_ha_state()
