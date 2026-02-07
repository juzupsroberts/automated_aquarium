import RPi.GPIO as GPIO
import time
from config import BUZZER_PIN

class Buzzer:
    def __init__(self):
        GPIO.setmode(GPIO.BCM)
        GPIO.setwarnings(False)

        GPIO.setup(BUZZER_PIN, GPIO.OUT)

        self.pwm = GPIO.PWM(BUZZER_PIN, 2000)  # 2 kHz default
        self.pwm.start(0)

    def alarm_pattern(self):
        print("UZMANĪBU! KONSTATĒTA NOPLŪDE")

        # Ātri pīkstieni
        for _ in range(10):
            self.pwm.ChangeFrequency(2500)
            self.pwm.ChangeDutyCycle(60)
            time.sleep(0.03)
            self.pwm.ChangeDutyCycle(0)
            time.sleep(0.03)

        time.sleep(0.2)

        # Lēnāks, dziļāks tonis
        for _ in range(5):
            self.pwm.ChangeFrequency(1200)
            self.pwm.ChangeDutyCycle(50)
            time.sleep(0.15)
            self.pwm.ChangeDutyCycle(0)
            time.sleep(0.1)

        time.sleep(0.2)

        # Atkal ātrs pīkstiens
        for _ in range(10):
            self.pwm.ChangeFrequency(2500)
            self.pwm.ChangeDutyCycle(60)
            time.sleep(0.03)
            self.pwm.ChangeDutyCycle(0)
            time.sleep(0.03)

        self.pwm.ChangeDutyCycle(0)

    def stop(self):
        self.pwm.ChangeDutyCycle(0)

    def cleanup(self):
        self.pwm.stop()
