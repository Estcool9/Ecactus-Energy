"""UI setup; account identity is separate from sensor identity."""
from __future__ import annotations

from hashlib import sha256
import voluptuous as vol

from ecactusecos import EcactusEcosConnectionException, EcactusEcosException, EcactusEcosUnauthenticatedException
from ecactusecos.const import API_HOSTS
from homeassistant import config_entries
from homeassistant.const import CONF_HOST, CONF_ID, CONF_PASSWORD, CONF_USERNAME
from homeassistant.helpers import selector

from .client import ResilientEcactusEcos
from .const import CONF_MINIMAL_VIEW, CONF_POLL_INTERVAL, DOMAIN, POLL_INTERVALS, poll_interval

SCHEMA = vol.Schema({
    vol.Required(CONF_USERNAME): str,
    vol.Required(CONF_PASSWORD): selector.TextSelector(selector.TextSelectorConfig(type=selector.TextSelectorType.PASSWORD)),
    vol.Required(CONF_HOST, default=API_HOSTS[0]): selector.SelectSelector(selector.SelectSelectorConfig(options=API_HOSTS)),
})


class EcactusEnergyConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    VERSION = 2

    @staticmethod
    def async_get_options_flow(config_entry):
        return EcactusEnergyOptionsFlow()

    async def async_step_user(self, user_input=None):
        errors = {}
        if user_input is not None:
            account = f"{user_input[CONF_HOST]}:{user_input[CONF_USERNAME].strip().lower()}"
            await self.async_set_unique_id(account)
            self._abort_if_unique_id_configured()
            client = ResilientEcactusEcos(user_input[CONF_USERNAME], user_input[CONF_PASSWORD], user_input[CONF_HOST], request_timeout=30)
            try:
                await client.authenticate()
            except EcactusEcosConnectionException:
                errors["base"] = "cannot_connect"
            except EcactusEcosUnauthenticatedException:
                errors["base"] = "invalid_auth"
            except (EcactusEcosException, KeyError, ValueError, TypeError):
                errors["base"] = "unknown"
            else:
                return self.async_create_entry(
                    title=user_input[CONF_USERNAME],
                    data={**user_input, CONF_ID: sha256(account.encode()).hexdigest()[:24], "native_energy": True},
                )
        return self.async_show_form(step_id="user", data_schema=SCHEMA, errors=errors)

class EcactusEnergyOptionsFlow(config_entries.OptionsFlowWithReload):
    """Adjust cloud request interval and presentation without changing IDs."""

    async def async_step_init(self, user_input=None):
        if user_input is not None:
            return self.async_create_entry(title="", data={**self.config_entry.options, **user_input})
        options = self.config_entry.options
        schema = vol.Schema({
            vol.Required(CONF_POLL_INTERVAL, default=poll_interval(options)): vol.In(POLL_INTERVALS),
            vol.Required(CONF_MINIMAL_VIEW, default=options.get(CONF_MINIMAL_VIEW, True)): bool,
        })
        return self.async_show_form(step_id="init", data_schema=schema)
