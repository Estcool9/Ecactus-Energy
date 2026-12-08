"""Resilient cloud adapter, derived from the Apache-2.0 Ecactus Ecos integration."""
import asyncio
import logging

from ecactusecos import EcactusEcos, EcactusEcosConnectionException

from .const import MAX_ATTEMPTS, REQUEST_TIMEOUT

_LOGGER = logging.getLogger(__name__)


class ResilientEcactusEcos(EcactusEcos):
    """Retry transport failures for login and read-only API calls."""

    async def request(self, method, url, data=None, callback=None, params=None):
        for attempt in range(MAX_ATTEMPTS):
            try:
                async with asyncio.timeout(REQUEST_TIMEOUT):
                    return await super().request(method, url, data=data, callback=callback, params=params)
            except (TimeoutError, EcactusEcosConnectionException) as exc:
                if attempt == MAX_ATTEMPTS - 1:
                    raise EcactusEcosConnectionException("Cloud transport retries exhausted") from exc
                _LOGGER.debug("Retrying cloud transport (%s/%s)", attempt + 2, MAX_ATTEMPTS)
                await asyncio.sleep(0.5 * (attempt + 1))
