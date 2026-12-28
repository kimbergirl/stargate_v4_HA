"""Constants for the Stargate v4 integration."""

from datetime import timedelta

DOMAIN = "stargate"
DEFAULT_PORT = 80
SCAN_INTERVAL = timedelta(seconds=15)

# Do not add endpoints that are not present in the v4 Swagger specification.
BUTTON_COMMANDS = {
    "wormhole_off": "/do/wormhole_off",
    "wormhole_on": "/do/wormhole_on",
    "volume_up": "/do/volume_up",
    "volume_down": "/do/volume_down",
    "simulate_incoming": "/do/simulate_incoming",
}
