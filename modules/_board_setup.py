# Based on IPST-WiFi by Sonthaya Nongnuch

from machine import Pin
from neopixel import NeoPixel

# Turn off the 3 RGB LEDs and the single status LED.
for pin, count in ((25, 3), (27, 1)):
    np = NeoPixel(Pin(pin, Pin.OUT), count)
    np.fill((0, 0, 0))
    np.write()

import buzzer

buzzer.off()

import display
