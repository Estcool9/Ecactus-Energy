"""One coordinator and one client per Ecactus account."""
from __future__ import annotations

import asyncio
from datetime import timedelta
import logging
import time

from ecactusecos import EcactusEcosException, EcactusEcosUnauthenticatedException
from ecactusecos.const import DEVICE_ALIAS_NAME
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .const import POLL_INTERVAL, UPDATE_TIMEOUT
from .energy import normalize_measurements, split_power

_LOGGER = logging.getLogger(__name__)


class EcactusCoordinator(DataUpdateCoordinator):
    """Fetch only one measurement snapshot per successful update."""

    def __init__(self, hass, entry, client):
        super().__init__(hass, _LOGGER, config_entry=entry, name="Ecactus Energy",
                         update_interval=timedelta(seconds=POLL_INTERVAL), always_update=True)
        self.client = client

    async def _async_update_data(self):
        try:
            async with asyncio.timeout(UPDATE_TIMEOUT):
                try:
                    return await self._fetch()
                except EcactusEcosUnauthenticatedException:
                    self.client.invalidate_authentication()
                    return await self._fetch()
        except (EcactusEcosException, TimeoutError, KeyError, TypeError, ValueError) as exc:
            # API errors can include sensitive payloads. Never include them in logs.
            raise UpdateFailed(f"Ecactus cloud update failed ({type(exc).__name__})") from None

    async def _fetch(self):
        if not self.client.is_authenticated():
            await self.client.authenticate()
        if not self.client.get_device_ids():
            await self.client.device_overview()
        actuals = await self.client.actuals()
        if not isinstance(actuals, dict) or not actuals:
            raise UpdateFailed("No inverter telemetry returned")
        values, devices = normalize_measurements(actuals)
        if not any(value is not None for value in values.values()):
            raise UpdateFailed("No valid inverter telemetry returned")
        values.update(split_power(values))
        aliases = {
            str(device_id): str(device.get(DEVICE_ALIAS_NAME) or "Inverter")
            for device_id, device in (self.client._devices or {}).items()
            if isinstance(device, dict)
        }
        return {"values": values, "devices": devices, "aliases": aliases, "timestamp": time.monotonic()}
