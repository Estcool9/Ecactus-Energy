"""Ecactus Energy, an independent community successor to Ecactus Ecos (Apache-2.0)."""
from __future__ import annotations

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_HOST, CONF_USERNAME, CONF_PASSWORD, Platform
from homeassistant.core import HomeAssistant

from .client import ResilientEcactusEcos
from .const import DOMAIN, RAW_KEYS
from .coordinator import EcactusCoordinator

PLATFORMS = [Platform.SENSOR]


async def async_migrate_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Fix the old boolean account ID without touching historical entity IDs."""
    if entry.version == 1:
        account = f"{entry.data[CONF_HOST]}:{entry.data[CONF_USERNAME].strip().lower()}"
        hass.config_entries.async_update_entry(entry, unique_id=account, version=2)
    return entry.version == 2


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    client = ResilientEcactusEcos(
        username=entry.data[CONF_USERNAME], password=entry.data[CONF_PASSWORD],
        api_host=entry.data[CONF_HOST], source_types=list(RAW_KEYS), request_timeout=30,
    )
    coordinator = EcactusCoordinator(hass, entry, client)
    await coordinator.async_config_entry_first_refresh()
    entry.runtime_data = coordinator
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
