"""Common Stargate entity settings."""

from __future__ import annotations

from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN
from .coordinator import StargateCoordinator


class StargateEntity(CoordinatorEntity[StargateCoordinator]):
    """Base entity for data belonging to one Stargate device."""

    _attr_has_entity_name = True

    def __init__(self, coordinator: StargateCoordinator, entry, key: str) -> None:
        super().__init__(coordinator)
        self._attr_unique_id = f"{entry.entry_id}_{key}"
        self._entry = entry

    @property
    def device_info(self) -> DeviceInfo:
        system = (self.coordinator.data or {}).get("system", {})
        return DeviceInfo(
            identifiers={(DOMAIN, self._entry.entry_id)},
            name=self._entry.title,
            manufacturer="The Stargate Project",
            model="Stargate v4",
            sw_version=system.get("software_version"),
        )
