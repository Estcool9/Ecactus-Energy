"""One coordinator and one client per Ecactus account."""
from __future__ import annotations

import asyncio
from datetime import timedelta
import logging
import time

from ecactusecos import EcactusEcosException, EcactusEcosUnauthenticatedException
from ecactusecos.const import DEVICE_ALIAS_NAME
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .const import FAILURE_RETRY_AFTER, UPDATE_TIMEOUT, poll_interval
from .energy import normalize_measurements, split_power

_LOGGER = logging.getLogger(__name__)


class EcactusCoordinator(DataUpdateCoordinator):
    """Fetch only one measurement snapshot per successful update."""

    def __init__(self, hass, entry, client):
        super().__init__(hass, _LOGGER, config_entry=entry, name="Ecactus Energy",
                         update_interval=timedelta(seconds=poll_interval(entry.options)), always_update=True)
        self.client = client
        self.last_success_at = None
        self.last_change_at = None
        self._last_values = None

    async def _async_update_data(self):
        try:
            async with asyncio.timeout(UPDATE_TIMEOUT):
                try:
                    snapshot = await self._fetch()
                except EcactusEcosUnauthenticatedException:
                    self.client.invalidate_authentication()
                    snapshot = await self._fetch()
                self._record_success(snapshot)
                return snapshot
        except UpdateFailed as exc:
            raise UpdateFailed(str(exc), retry_after=FAILURE_RETRY_AFTER) from None
        except (EcactusEcosException, TimeoutError, KeyError, TypeError, ValueError) as exc:
            # API errors can include sensitive payloads. Never include them in logs.
            raise UpdateFailed(f"Ecactus cloud update failed ({type(exc).__name__})",
                               retry_after=FAILURE_RETRY_AFTER) from None

    def _record_success(self, snapshot):
        """Track receipt and observed value changes, not inverter sample age."""
        self.last_success_at = snapshot["timestamp"]
        values = snapshot["values"]
        if values != self._last_values:
            self.last_change_at = self.last_success_at
            self._last_values = dict(values)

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
