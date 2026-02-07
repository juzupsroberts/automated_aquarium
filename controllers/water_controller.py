import time
from config import (
    SWITCH_TIME,
    MAX_DRAIN_TIME,
    MAX_FILL_TIME
)


class WaterController:
    def __init__(self, min_level, max_level, pump, wait_time):
        # Apakšējā līmeņa sensors (MIN)
        self.min_level = min_level

        # Augšējā līmeņa sensors (MAX)
        self.max_level = max_level

        # Ūdens sūknis (izmanto gan nosūkšanai, gan uzpildei)
        self.pump = pump

        # Laiks starp ūdens maiņas cikliem
        self.wait_time = wait_time

        # Pašreizējais stāvoklis (FSM)
        self.state = "WAIT"

        # Laika atzīmes katram stāvoklim
        self.wait_start = None
        self.drain_start = None
        self.switch_start = None
        self.fill_start = None

        # Sistēmas vadības flagi
        self.paused = False
        self.enabled = True

        # Cilvēkam saprotams sūkņa stāvoklis (UI / logiem)
        self.pump_mode = "Gaida"

        # Iekšējais notikumu žurnāls
        self.log_lines = []
        self._log("[WATER] Sukna sistema aktivizeta")

    def _log(self, msg: str):
        # Izdrukā ziņu konsolē
        print(msg)
        # Saglabā
        self.log_lines.append(msg)

    def disable(self):
        # Pilnībā atslēdz ūdens maiņas sistēmu
        self.enabled = False
        self.paused = True

        # Drošībai izslēdz sūkni
        self.pump.off()
        self.pump_mode = "Gaida"

        self._log("[WATER] Ūdens maiņa izslēgta (Disabled)")

# iespēja vēlāk pievienot funkciju, kas lauj rediģēt iestatījumus
  #  def apply_config(self, wait_time):
  #      # Atjauno cikla intervālu
  #      self.wait_time = wait_time
  #      # Restartē ciklu ar jauniem parametriem
  #      self.reset_cycle()
 #       # Atjauno sistēmas darbību
  #      self.enabled = True
 #       self.paused = False

    def reset_cycle(self):
        # Pilnībā restartē ūdens maiņas ciklu
        self._log("[WATER] Cycle reset")

        # Izslēdz sūkni
        self.pump.off()
        self.pump_mode = "Gaida"

        # Atgriežas sākuma stāvoklī
        self.state = "WAIT"

        # Notīra laika atzīmes
        self.wait_start = None
        self.drain_start = None
        self.switch_start = None
        self.fill_start = None

        self.paused = False

    def step(self):
        # step (viens vadības solis, kuru izsauc SystemManager ar QTimer)

        if not self.enabled or self.paused: # ja nav
            return

        now = time.time()

    # ================= GAIDĪŠANA =================
        if self.state == "WAIT":
            if self.wait_start is None:
                # Ieiet WAIT stāvoklī
                self.wait_start = now
                self.pump.off()
                self.pump_mode = "Gaida"

            elif now - self.wait_start >= self.wait_time:
                # Pēc gaidīšanas laika pāriet uz nosūkšanu
                self.state = "DRAIN"
                self.drain_start = None

    # ================= NOSŪKŠANA =================
        elif self.state == "DRAIN":
            if self.drain_start is None:
                # Sāk nosūkšanu
                self.drain_start = now
                self.pump.on()
                self.pump_mode = "Nosūkšana"

            if self.min_level.reached():
                # Sasniegts minimālais līmenis
                self.pump.off()
                self.pump_mode = "Gaida"

                self._log("[WATER] MIN level reached")

                # Pāriet uz pārejas pauzi
                self.state = "SWITCH"
                self.switch_start = None

            elif now - self.drain_start >= MAX_DRAIN_TIME:
                # Drošība, nosūkšana pārāk ilga
                self._log("[WATER] ERROR: DRAIN TIMEOUT - cycle reset")
                self.reset_cycle()
                return

    # ================= PĀRSLĒGŠANĀS =================
        elif self.state == "SWITCH":
            if self.switch_start is None:
                # Pauze starp virzienu maiņu
                self.switch_start = now
                self.pump.off()
                self.pump_mode = "Gaida"

            elif now - self.switch_start >= SWITCH_TIME:
                # Pāriet uz uzpildi
                self.state = "FILL"
                self.fill_start = None

    # ================= UZPILDE =================
        elif self.state == "FILL":
            if self.fill_start is None:
                # Sāk uzpildi
                self.fill_start = now
                self.pump.on()
                self.pump_mode = "Uzpilde"

            if self.max_level.reached():
                # Sasniegts maksimālais līmenis
                self.pump.off()
                self.pump_mode = "Gaida"

                self._log("[WATER] MAX level reached")

                # Cikls pabeigts → atpakaļ uz WAIT
                self.state = "WAIT"
                self.wait_start = None

            elif now - self.fill_start >= MAX_FILL_TIME:
                # Drošība, uzpilde pārāk ilga
                self._log("[WATER] ERROR: UZPILDIŠANAS TIMEOUT - jauns cikls")
                self.reset_cycle()
                return

    def state_lv(self):
        #  stāvokļu tulkojums uz latviešu valodu
        return {
            "WAIT": "Gaida",
            "DRAIN": "Nosūkšana",
            "SWITCH": "Pārslēgšanās",
            "FILL": "Uzpilde",
        }.get(self.state, self.state)

    def wait_remaining_time(self):
        # Atlikušais gaidīšanas laiks sekundēs
        if self.state != "WAIT" or self.wait_start is None:
            return None

        rem = int(self.wait_time - (time.time() - self.wait_start))
        return max(0, rem)
