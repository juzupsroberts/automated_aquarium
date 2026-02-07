import pigpio
from config import LED_PWM_FREQ

class LedPWM:
    def __init__(self, pin):
        self.pin = pin
        self.pi = pigpio.pi()
        if not self.pi.connected:
            raise RuntimeError("pigpio not running")

        self.pi.set_mode(pin, pigpio.OUTPUT)
        self.pi.set_PWM_frequency(pin, LED_PWM_FREQ) # Uzstāda PWM frekvenci LED vadībai
        self.pi.set_PWM_range(pin, 100)              # Nosaka PWM diapazonu 0–100

    def visible_pwm(self, x, gamma=2.2):
        return (x / 100.0) ** gamma * 100.0 # ** ir pakāpe

    def set_power(self, power):
        power = max(0.0, min(power, 100.0))          # ierobežo power vērtību
        corrected = self.visible_pwm(power)          # pielieto vērtību pēc korekcijas
        self.pi.set_PWM_dutycycle(self.pin, int(corrected))
    # bez šīs korekcijas acs redzētu apmēram tā:
    # 0–20 %  gandrīz tumšs
    # 20–60 % straujš spilgtuma pieagums
    # 60–100 % gandrīz nekādas izmaiņas


    def off(self):
        self.pi.set_PWM_dutycycle(self.pin, 0)

    def cleanup(self):
        self.pi.set_PWM_dutycycle(self.pin, 0)
        self.pi.stop()
