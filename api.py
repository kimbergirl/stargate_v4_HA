"""Async HTTP client for the unmodified Stargate Control API v1.0.0.

All routes are relative to the documented /stargate base path.
POST parameter values are HTTP *headers*, not JSON or query parameters.
"""

from __future__ import annotations

import asyncio
from collections.abc import Mapping
from typing import Any

from aiohttp import ClientError, ClientSession, ClientTimeout


class StargateAPIError(Exception):
    """The Stargate returned an error or an unexpected response."""


class StargateConnectionError(StargateAPIError):
    """Could not contact the Stargate."""


class StargateAPI:
    """Wrapper around the documented Stargate v4 HTTP API."""

    def __init__(self, session: ClientSession, host: str, port: int = 80) -> None:
        self._session = session
        self._base_url = f"http://{host}:{port}/stargate"
        # A gate executes physical actions; concurrent calls must not overlap.
        self._action_lock = asyncio.Lock()

    async def _request(
        self,
        method: str,
        path: str,
        *,
        headers: Mapping[str, str] | None = None,
        expect: type = dict,
    ) -> Any:
        try:
            async with self._session.request(
                method,
                f"{self._base_url}{path}",
                headers=headers,
                timeout=ClientTimeout(total=10),
            ) as response:
                response.raise_for_status()
                if expect is type(None):
                    await response.read()
                    return None
                payload = await response.json(content_type=None)
        except (ClientError, TimeoutError, asyncio.TimeoutError, OSError) as exc:
            raise StargateConnectionError(f"Stargate request failed: {path}: {exc}") from exc
        except (ValueError, UnicodeDecodeError) as exc:
            raise StargateAPIError(f"Invalid JSON from {path}") from exc

        if not isinstance(payload, expect):
            raise StargateAPIError(f"Unexpected Stargate response shape at {path}")
        return payload

    async def is_alive(self) -> bool:
        payload = await self._request("GET", "/get/is_alive")
        if not isinstance(payload.get("is_alive"), bool):
            raise StargateAPIError("Missing/invalid is_alive response field")
        return payload["is_alive"]

    async def dialing_status(self) -> dict[str, Any]:
        return await self._request("GET", "/get/dialing_status")

    async def system_info(self) -> dict[str, Any]:
        return await self._request("GET", "/get/system_info")

    async def get_address_book(self, address_type: str) -> list[dict[str, Any]]:
        if address_type not in ("standard", "fan"):
            raise ValueError("Address book type must be 'standard' or 'fan'")
        return await self._request(
            "GET", f"/get/address_book?type={address_type}", expect=list
        )

    async def get_symbols(self) -> list[dict[str, Any]]:
        return await self._request("GET", "/get/symbols", expect=list)

    async def get_local_address(self) -> list[int]:
        return await self._request("GET", "/get/local_address", expect=list)

    async def command(self, path: str, *, headers: Mapping[str, str] | None = None) -> None:
        # Whitelist supported actions. No arbitrary URL / command execution.
        from .const import BUTTON_COMMANDS

        if path not in (*BUTTON_COMMANDS.values(), "/do/dhd_press", "/do/chevron_cycle"):
            raise ValueError(f"Unsupported Stargate action: {path}")
        async with self._action_lock:
            await self._request("POST", path, headers=headers, expect=type(None))

    async def press_symbol(self, symbol: int) -> None:
        if isinstance(symbol, bool) or not isinstance(symbol, int) or symbol < 0:
            raise ValueError("symbol must be a nonnegative integer")
        await self.command("/do/dhd_press", headers={"symbol": str(symbol)})

    async def cycle_chevron(self, chevron_number: int) -> None:
        if (
            isinstance(chevron_number, bool)
            or not isinstance(chevron_number, int)
            or chevron_number < 1
        ):
            raise ValueError("chevron_number must be a positive integer")
        await self.command(
            "/do/chevron_cycle", headers={"chevron_number": str(chevron_number)}
        )
