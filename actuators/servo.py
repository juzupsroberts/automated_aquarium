import time
# time.sleep tiek izmantots mehāniskai aizturei (servo kustībai, barības dozēšanai)
import pigpio
# pigpio – precīza GPIO vadības bibliotēka (PWM/servo ar mikrosekundēm)
from config import SERVO_PIN, OPEN_DUTY, CLOSE_DUTY
# SERVO_PIN   – GPIO pins, kur pieslēgts servo
# OPEN_DUTY   – servo “atvērts” stāvoklis procentos (0–100)
# CLOSE_DUTY  – servo “aizvērts” stāvoklis procentos (0–100)

class ServoController:
    def __init__(self):
        self.pi = pigpio.pi()
        # Izveido savienojumu ar pigpio daemonu

        if not self.pi.connected:
            # Ja pigpiod nedarbojas vai nav pieejams
            raise RuntimeError("pigpio not working")
            #  aptur programmu, jo bez pigpio servo nedrīkst vadīt
    def duty_convert(self, duty):
        # Pigpio servo vadība strādā mikrosekundēs
        # tāpēc duty (0–100 %) jāpārveido uz impulsu platumu (µs)
        # duty 0–100 % > aptuveni 500–2500 µs
        # 500 mikrosek.  aputveni servo minimālā pozīcija
        # 2500 mikrosek.  aptuveni servo maksimālā pozīcija
        return int(500 + (duty / 100.0) * 2000)

    def move(self, duty):
        pulse = self.duty_convert(duty) # Aprēķina impulsu platumu, mikrosekundes
        self.pi.set_servo_pulsewidth(SERVO_PIN, pulse) # sāk kustību
        time.sleep(0.3)                         # Ļauj servo mehāniski sasniegt pozīciju
        self.pi.set_servo_pulsewidth(SERVO_PIN, 0) # Izslēdz servo signālu, samazina drebēšanu

    def dispense(self, duration):
        self.move(OPEN_DUTY)   # Atver servo lidz atvertam stavoklim
        time.sleep(duration)   # Barības biršanas laiks
        self.move(CLOSE_DUTY)  # Aizver servo (atgriež sākuma pozīcijā)

    def cleanup(self):
        #  pigpio atbrīvošana
        self.pi.set_servo_pulsewidth(SERVO_PIN, 0)
        # Garantē, ka servo signāls ir izslēgts
        self.pi.stop()
        # Atvieno pigpio savienojumu
        # (NEAPTUR pigpiod – tikai šo klientu)


# ===== lai sākumā jau nepalaiz =====
_servo = None
# Globāla servo instance (lazy init)

def init_servo():
    # Inicializē servo tikai tad, kad tas tiešām vajadzīgs
    global _servo
    if _servo is None:
        _servo = ServoController()
        # Izveido ServoController

def dispense_food(duration):
    # Publiska funkcija barošanas veikšanai
    if _servo is None:
        init_servo()
        # Ja servo vēl nav inicializēts, izdara to šeit
    _servo.dispense(duration)
    # Izpilda barošanas ciklu


def cleanup():
    global _servo
    if _servo:
        _servo.cleanup()
        # Atbrīvo pigpio resursus
        _servo = None
        # Nodzēš stavokli (ļauj atkārtoti init, ja vajag)
