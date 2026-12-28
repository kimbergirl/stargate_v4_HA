"""Stargate binary status sensors."""

from __future__ import annotations

from homeassistant.components.binary_sensor import BinarySensorEntity, BinarySensorEntityDescription

from .entity import StargateEntity


BINARY_SENSORS = (
    BinarySensorEntityDescription(key="online", name="Online"),
    BinarySensorEntityDescription(key="wormhole", name="Wormhole active"),
    BinarySensorEntityDescription(key="black_hole", name="Black hole connected"),
)


async def async_setup_entry(hass, entry, async_add_entities) -> None:
    coordinator = entry.runtime_data
    async_add_entities(
        StargateBinarySensor(coordinator, entry, desc) for desc in BINARY_SENSORS
    )


class StargateBinarySensor(StargateEntity, BinarySensorEntity):
    """Boolean state from the API."""

    def __init__(self, coordinator, entry, description: BinarySensorEntityDescription) -> None:
        super().__init__(coordinator, entry, description.key)
        self.entity_description = description

    @property
    def available(self) -> bool:
        # Distinguish an offline gate from a stale "on" value.
        if self.entity_description.key == "online":
            return True
        return super().available

    @property
    def is_on(self) -> bool | None:
        if self.entity_description.key == "online":
            return self.coordinator.last_update_success and bool(
                (self.coordinator.data or {}).get("alive", False)
            )
        dialing = (self.coordinator.data or {}).get("dialing", {})
        key = {
            "wormhole": "wormhole_active",
            "black_hole": "black_hole_connected",
        }[self.entity_description.key]
        value = dialing.get(key)
        return value if isinstance(value, bool) else None
