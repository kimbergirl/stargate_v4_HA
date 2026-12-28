"""Shared polling and command coordination for Stargate v4."""

from __future__ import annotations

import asyncio
import logging
from typing import Any

from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .api import StargateAPI, StargateAPIError
from .const import BUTTON_COMMANDS, SCAN_INTERVAL

_LOGGER = logging.getLogger(__name__)


class StargateCoordinator(DataUpdateCoordinator[dict[str, Any]]):
    """Fetch one shared status snapshot for all Stargate entities."""

    def __init__(self, hass, api: StargateAPI) -> None:
        super().__init__(
            hass,
            logger=_LOGGER,
            name="Stargate",
            update_interval=SCAN_INTERVAL,
        )
        self.api = api

    async def _async_update_data(self) -> dict[str, Any]:
        try:
            # The readiness endpoint alone does not supply gate state.
            alive = await self.api.is_alive()
            if not alive:
                raise UpdateFailed("Stargate reports it is not ready")
            dialing, system = await asyncio.gather(
                self.api.dialing_status(), self.api.system_info()
            )
            return {"alive": alive, "dialing": dialing, "system": system}
        except StargateAPIError as exc:
            raise UpdateFailed(str(exc)) from exc

    async def async_execute(self, action: str) -> None:
        """Run a documented command and immediately refresh HA state."""
        if action not in BUTTON_COMMANDS:
            raise ValueError(f"Unknown Stargate button action: {action}")
        await self.api.command(BUTTON_COMMANDS[action])
        await self.async_request_refresh()
