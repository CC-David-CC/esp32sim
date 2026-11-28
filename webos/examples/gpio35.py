from machine import Pin
from time import sleep_ms

button = Pin(35, Pin.IN)
previous = None
changes = 0
while changes < 3:
    level = button.value()
    if level != previous:
        print("GPIO35", level, "released" if level else "pressed")
        previous = level
        changes += 1
    sleep_ms(10)
