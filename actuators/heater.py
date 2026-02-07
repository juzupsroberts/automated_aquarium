import RPi.GPIO as GPIO
from config import HEATER_PIN

class Heater:
    def __init__(self):
        GPIO.setup(HEATER_PIN, GPIO.OUT)
        self.state = False
        self.off()

    def on(self):
        GPIO.output(HEATER_PIN, GPIO.HIGH)
        self.state = True

    def off(self):
        GPIO.output(HEATER_PIN, GPIO.LOW)
        self.state = False
