import RPi.GPIO as GPIO
import time
from config import BLOCKED, LEVEL_CONFIRM_TIME

class IRSensor:
    def __init__(self, pin):
        self.pin = pin
        GPIO.setup(pin, GPIO.IN, pull_up_down=GPIO.PUD_UP)
        self._start = None

    def reached(self):
        if GPIO.input(self.pin) == BLOCKED:
            if self._start is None:
                self._start = time.time()
            if time.time() - self._start >= LEVEL_CONFIRM_TIME:
                return True
        else:
            self._start = None
        return False
