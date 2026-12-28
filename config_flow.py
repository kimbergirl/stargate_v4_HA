"""Configuration flow for Stargate v4."""

from __future__ import annotations

import voluptuous as vol

from homeassistant import config_entries
from homeassistant.const import CONF_HOST, CONF_PORT
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .api import StargateAPI, StargateAPIError
from .const import DEFAULT_PORT, DOMAIN


class StargateConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    """Configure Stargate v4."""

    VERSION = 1

    async def async_step_user(self, user_input=None):
        errors = {}

        if user_input is not None:
            host = user_input[CONF_HOST]
            port = user_input[CONF_PORT]

            api = StargateAPI(
                async_get_clientsession(self.hass),
                host,
                port,
            )

            try:
                alive = await api.is_alive()

                if not alive:
                    errors["base"] = "cannot_connect"
                else:
                    system = await api.system_info()

                    await self.async_set_unique_id(
                        f"{host}:{port}"
                    )

                    self._abort_if_unique_id_configured()

                    return self.async_create_entry(
                        title=system.get(
                            "gate_name",
                            f"Stargate ({host})"
                        ),
                        data={
                            CONF_HOST: host,
                            CONF_PORT: port,
                        },
                    )

            except StargateAPIError:
                errors["base"] = "cannot_connect"

        return self.async_show_form(
            step_id="user",
            data_schema=vol.Schema(
                {
                    vol.Required(
                        CONF_HOST,
                        default="stargate.local"
                    ): str,

                    vol.Required(
                        CONF_PORT,
                        default=DEFAULT_PORT
                    ): vol.All(
                        vol.Coerce(int),
                        vol.Range(min=1, max=65535),
                    ),
                }
            ),
            errors=errors,
        )