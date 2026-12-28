"""Stargate dialing and system sensors."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable

from homeassistant.components.sensor import SensorEntity, SensorEntityDescription
from homeassistant.const import EntityCategory, UnitOfTime

from .entity import StargateEntity


def _operating_state(data: dict[str, Any]) -> str | None:
    """Infer a useful display state; not an API-provided field."""
    if not {"wormhole_active", "locked_chevrons_incoming", "locked_chevrons_outgoing"} <= data.keys():
        return None
    if data["wormhole_active"]:
        return "Connected"
    if data["locked_chevrons_incoming"]:
        return "Incoming dialing"
    if data["locked_chevrons_outgoing"] or data.get("address_buffer_outgoing"):
        return "Outgoing dialing"
    return "Idle"


@dataclass(frozen=True, kw_only=True)
class StargateSensorDescription(SensorEntityDescription):
    """Map one HA sensor to its documented source data."""

    source: str
    field: str | None = None
    compute: Callable[[dict[str, Any]], Any] | None = None


SENSORS = (
    StargateSensorDescription(
        key="gate_status", name="Gate status", source="dialing", compute=_operating_state
    ),
    StargateSensorDescription(
        key="destination", name="Destination", source="dialing", field="connected_planet"
    ),
    StargateSensorDescription(
        key="chevrons_outgoing", name="Outgoing chevrons", source="dialing", field="locked_chevrons_outgoing"
    ),
    StargateSensorDescription(
        key="chevrons_incoming", name="Incoming chevrons", source="dialing", field="locked_chevrons_incoming"
    ),
    StargateSensorDescription(
        key="wormhole_open_time", name="Wormhole open time", source="dialing", field="wormhole_open_time",
        native_unit_of_measurement=UnitOfTime.SECONDS,
    ),
    StargateSensorDescription(
        key="time_remaining", name="Wormhole time remaining", source="dialing", field="wormhole_time_till_close",
        native_unit_of_measurement=UnitOfTime.SECONDS,
    ),
    StargateSensorDescription(
        key="software_version", name="Software version", source="system", field="software_version",
        entity_category=EntityCategory.DIAGNOSTIC,
    ),
    StargateSensorDescription(
        key="dialer_mode", name="Dialer mode", source="system", field="dialer_mode",
        entity_category=EntityCategory.DIAGNOSTIC,
    ),
)


async def async_setup_entry(hass, entry, async_add_entities) -> None:
    coordinator = entry.runtime_data
    async_add_entities(StargateSensor(coordinator, entry, description) for description in SENSORS)


class StargateSensor(StargateEntity, SensorEntity):
    """A value reported by the Stargate API."""

    def __init__(self, coordinator, entry, description: StargateSensorDescription) -> None:
        super().__init__(coordinator, entry, description.key)
        self.entity_description = description

    @property
    def native_value(self) -> Any:
        description = self.entity_description
        source = (self.coordinator.data or {}).get(description.source, {})
        if description.compute is not None:
            return description.compute(source)
        return source.get(description.field)

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        if self.entity_description.key != "gate_status":
            return None
        dialing = (self.coordinator.data or {}).get("dialing", {})
        return {
            key: dialing[key]
            for key in ("address_buffer_outgoing", "address_buffer_incoming", "local_address", "wormhole_max_time")
            if key in dialing
        }
