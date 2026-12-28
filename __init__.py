"""Home Assistant integration for an unmodified Stargate v4 Raspberry Pi."""

from __future__ import annotations

import voluptuous as vol

from homeassistant.config_entries import ConfigEntry, ConfigEntryState
from homeassistant.const import ATTR_CONFIG_ENTRY_ID, CONF_HOST, CONF_PORT, Platform
from homeassistant.core import HomeAssistant, ServiceCall, SupportsResponse
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers import config_validation as cv

from .api import StargateAPI, StargateAPIError
from .const import DEFAULT_PORT, DOMAIN
from .coordinator import StargateCoordinator

PLATFORMS = (Platform.SENSOR, Platform.BINARY_SENSOR, Platform.BUTTON)

# Explicit config_entry_id keeps commands safe when several gates are installed.
_COMMON_SERVICE_FIELDS = {vol.Required(ATTR_CONFIG_ENTRY_ID): cv.string}


def _entry_coordinator(hass: HomeAssistant, call: ServiceCall) -> StargateCoordinator:
    entry = hass.config_entries.async_get_entry(call.data[ATTR_CONFIG_ENTRY_ID])
    if entry is None or entry.domain != DOMAIN or entry.state is not ConfigEntryState.LOADED:
        raise HomeAssistantError("Stargate configuration entry is not loaded")
    return entry.runtime_data


async def async_setup(hass: HomeAssistant, config: dict) -> bool:
    """Register documented Stargate actions once."""

    async def press_symbol(call: ServiceCall) -> None:
        coordinator = _entry_coordinator(hass, call)
        try:
            await coordinator.api.press_symbol(call.data["symbol"])
            await coordinator.async_request_refresh()
        except StargateAPIError as exc:
            raise HomeAssistantError(f"Stargate DHD press failed: {exc}") from exc

    async def cycle_chevron(call: ServiceCall) -> None:
        coordinator = _entry_coordinator(hass, call)
        try:
            await coordinator.api.cycle_chevron(call.data["chevron_number"])
            await coordinator.async_request_refresh()
        except StargateAPIError as exc:
            raise HomeAssistantError(f"Stargate chevron cycle failed: {exc}") from exc

    async def get_address_book(call: ServiceCall) -> dict:
        coordinator = _entry_coordinator(hass, call)
        try:
            entries = await coordinator.api.get_address_book(call.data["type"])
        except StargateAPIError as exc:
            raise HomeAssistantError(f"Stargate address book failed: {exc}") from exc
        return {"entries": entries}

    async def get_symbols(call: ServiceCall) -> dict:
        coordinator = _entry_coordinator(hass, call)
        try:
            symbols = await coordinator.api.get_symbols()
        except StargateAPIError as exc:
            raise HomeAssistantError(f"Stargate symbols failed: {exc}") from exc
        return {"symbols": symbols}

    async def get_local_address(call: ServiceCall) -> dict:
        coordinator = _entry_coordinator(hass, call)
        try:
            address = await coordinator.api.get_local_address()
        except StargateAPIError as exc:
            raise HomeAssistantError(f"Stargate local address failed: {exc}") from exc
        return {"address": address}

    hass.services.async_register(
        DOMAIN,
        "get_symbols",
        get_symbols,
        schema=vol.Schema(_COMMON_SERVICE_FIELDS),
        supports_response=SupportsResponse.ONLY,
    )
    hass.services.async_register(
        DOMAIN,
        "get_local_address",
        get_local_address,
        schema=vol.Schema(_COMMON_SERVICE_FIELDS),
        supports_response=SupportsResponse.ONLY,
    )
    hass.services.async_register(
        DOMAIN,
        "press_symbol",
        press_symbol,
        schema=vol.Schema({**_COMMON_SERVICE_FIELDS, vol.Required("symbol"): vol.All(vol.Coerce(int), vol.Range(min=0))}),
    )
    hass.services.async_register(
        DOMAIN,
        "cycle_chevron",
        cycle_chevron,
        schema=vol.Schema({**_COMMON_SERVICE_FIELDS, vol.Required("chevron_number"): vol.All(vol.Coerce(int), vol.Range(min=1))}),
    )
    hass.services.async_register(
        DOMAIN,
        "get_address_book",
        get_address_book,
        schema=vol.Schema({**_COMMON_SERVICE_FIELDS, vol.Required("type"): vol.In(["fan", "standard"])}),
        supports_response=SupportsResponse.ONLY,
    )
    return True


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Create the API connection and shared coordinator."""
    client = StargateAPI(
        async_get_clientsession(hass),
        entry.data[CONF_HOST],
        entry.data.get(CONF_PORT, DEFAULT_PORT),
    )
    coordinator = StargateCoordinator(hass, client)
    await coordinator.async_config_entry_first_refresh()
    entry.runtime_data = coordinator
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Unload all Stargate entity platforms."""
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
