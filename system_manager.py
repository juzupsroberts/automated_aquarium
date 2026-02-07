from PySide6.QtCore import QTimer  # Qt taimeris periodiskai system_step() izsaukšanai
import time  # laika funkcijai (time.time)
import threading  # pavedieni/thread (buzzeram, lai nebloķē sistēmu)
from feed_db import print_last_feed  # DB funkcija pēdējās barošanas izdrukai
from controllers.feeding_controller import FeedingController  # barošanas kontrolieris

from sensors.leak_sensor import LeakSensor  # noplūdes sensors
from actuators.buzzer import Buzzer  # buzzer klases importēšana

class SystemManager:
    def __init__(self, feeding_ctrl, water_ctrl, pump):
        # ===== ārējie kontrolieri =====
        self.feeding_ctrl = feeding_ctrl    # barošanas loģika
        self.water_ctrl = water_ctrl        # ūdens līmeņa un sūkņa loģika
        self.pump = pump                    # sūknis (tiešai avārijas kontrolei)

        # ===== BUZZER =====
        self.buzzer = Buzzer()              # pīkstulis noplūdes gadījumā
        self.buzzer_played = False          # atzīmes punkts, lai pīkstulis neskan atkārtoti

        # ===== NOPLŪDE =====
        self.leak_sensor = LeakSensor()     # Ūdens sensors (noplūdes) sensors
        self.leak_active = False            # vai šobrīd ir aktīva noplūde
        self.leak_clear_start = None        # laiks, kad sākta noplūdes dzēšana
        self.buzzer_played = False          # pīkstulis vēl nav palaists

        # ===== LEAK UI =====
        self.leak_ui_status = "NONE"        # UI statusi NONE/ DETECTED /CLEARING
        self.leak_clear_seconds = 0         # atlikušās sekundes līdz noplūdes dzēšanai

        # ===== SYSTEM =====
        self.running = False                # vai sistēmas cikls ir aktīvs
        self.start_time = time.time()       # sistēmas palaišanas laiks
        self.LEAK_IGNORE_TIME = 5           # pirmās 5s ignorē leak

        self.timer = QTimer()               # Qt taimeris
        self.timer.timeout.connect(self.system_step)  # ik pēc intervāla izsauc system_step().
        # connect nozime kad ir signāls tad izsauc funkciju. Signāls  timeout

    def system_step(self):
        # galvenais sistēmas cikls (izsauc QTimer)

        if not self.running:        # ja sistēma nav palaista
            return                  # neko nedara

    # ===== STARTS =====
        if time.time() - self.start_time < self.LEAK_IGNORE_TIME:
            self.leak_ui_status = "NONE"    # UI nerāda noplūdi
            self.leak_clear_seconds = 0

            self.feeding_ctrl.step()        # barošana strādā
            self.water_ctrl.step()          # ūdens cikls strādā
            return                          # tālāk neturpina

    # ===== LEAK CHECK =====
        leak = self.leak_sensor.update()    # nolasa noplūdes sensoru

    # ===== LEAK DETECTED =====
        if leak:
            if not self.leak_active:        # ja šī ir pirmā noplūdes reize
                print("[LEAK] DETECTED – pump paused")
                self.buzzer_played = False  # atļauj atskaņot pīkstuli

            self.leak_active = True         # atzīmē, ka noplūde ir aktīva
            self.leak_clear_start = None    # notīra dzēšanas taimeri

         # UI statuss
            self.leak_ui_status = "DETECTED"
            self.leak_clear_seconds = 0

            # pumpis vienmēr OFF drošības dēļ
            try:
                self.pump.off()
            except Exception:
                pass

            # pīkstulis atskaņojas tikai vienu reizi
            if not self.buzzer_played:
                threading.Thread(
                    target=self.buzzer.alarm_pattern,  # pīkstiena skaņas "animācija"
                    daemon=True                        # aptur thread ja apturas main sistema
                ).start()
                self.buzzer_played = True              # pīkstulis palaists

            # barošana turpinās, bet ūdens sistēma BLOĶĒTA
            self.feeding_ctrl.step()
            return

    # ===== LEAK CLEARED =====
        if self.leak_active:

            # sāk noplūdes dzēšanas atskaiti
            if self.leak_clear_start is None:
                self.leak_clear_start = time.time()
                #print("[LEAK] CLEARING… 5s")

                self.leak_ui_status = "CLEARING"
                self.leak_clear_seconds = 5

            else:
                # atjauno atlikušās sekundes UI
                self.leak_clear_seconds = max(
                    0,
                    5 - int(time.time() - self.leak_clear_start)
                ) # izveidojas animācija, atskaite no 5 uz leju

            # ja 5 sekundes ir pagājušas
            if (self.leak_clear_start is not None and time.time() - self.leak_clear_start >= 5 ):
                print("[LEAK] CLEARED – resuming water cycle")

                self.leak_active = False  # noplūde vairs nav aktīva
                self.leak_clear_start = None

                self.leak_ui_status = "NONE"
                self.leak_clear_seconds = 0

                self.water_ctrl.reset_cycle()  # atsāk ūdens ciklu no sākuma

            # barošana turpinās, ūdens vēl joprojām bloķēts
            self.feeding_ctrl.step()
            return

    # ===== Normāla darbība =====
        self.leak_ui_satus = "NONE"  # UI rāda normālu stāvokli
        self.leak_clear_seconds = 0

        self.feeding_ctrl.step()     # barošana
        self.water_ctrl.step()       # ūdens cikls

        # ja tikko notika barošana
        if self.feeding_ctrl.feeding_happened:
            print_last_feed()        # izdrukā DB pēdējo barošanu
            self.feeding_ctrl.feeding_happened = False

    def start(self, interval_ms=50):
        self.running = True             # aktivizē sistēmu
        self.timer.start(interval_ms)   # palaiž QTimer ar noteiktu intervālu. šeit parādās timeout laiks

    def get_leak_ui_status(self):
        # metode UI, lai iegūtu noplūdes statusu
        return self.leak_ui_status, self.leak_clear_seconds
