# Same content as boards/manifest.py, except that this board supplies its own
# _boot.py, which also runs _board_setup.py.
freeze(
    "$(PORT_DIR)/modules",
    (
        "apa106.py",
        "espnow.py",
        "flashbdev.py",
        "inisetup.py",
        "machine.py",
    ),
)
include("$(MPY_DIR)/extmod/asyncio")

require("bundle-networking")

require("aioespnow")
require("dht")
require("ds18x20")
require("neopixel")
require("onewire")
require("umqtt.robust")
require("umqtt.simple")
require("upysh")

# _boot, _board_setup, buzzer, display, knob, switch
freeze("modules")
