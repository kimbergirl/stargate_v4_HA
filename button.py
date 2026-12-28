"""Manual Stargate API controls exposed as Home Assistant buttons."""

from __future__ import annotations

from homeassistant.components.button import ButtonEntity, ButtonEntityDescription
from homeassistant.exceptions import HomeAssistantError

from .api import StargateAPIError
from .entity import StargateEntity


BUTTONS = (
    ButtonEntityDescription(key="wormhole_off", name="Disconnect wormhole"),
    ButtonEntityDescription(key="wormhole_on", name="Open wormhole"),
    ButtonEntityDescription(key="volume_up", name="Volume up"),
    ButtonEntityDescription(key="volume_down", name="Volume down"),
    ButtonEntityDescription(key="simulate_incoming", name="Simulate incoming"),
)


async def async_setup_entry(hass, entry, async_add_entities) -> None:
    coordinator = entry.runtime_data
    async_add_entities(StargateButton(coordinator, entry, desc) for desc in BUTTONS)


class StargateButton(StargateEntity, ButtonEntity):
    """An individually pressable documented command."""

    def __init__(self, coordinator, entry, description: ButtonEntityDescription) -> None:
        super().__init__(coordinator, entry, description.key)
        self.entity_description = description

    async def async_press(self) -> None:
        try:
            await self.coordinator.async_execute(self.entity_description.key)
        except StargateAPIError as exc:
            raise HomeAssistantError(f"Stargate command failed: {exc}") from exc
