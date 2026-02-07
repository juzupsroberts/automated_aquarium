import time # sistēmas laiks , izmantots x asij (t [s])
from collections import deque # Deque (vecākie punkti automātiski pazūd
from PySide6.QtWidgets import QWidget, QVBoxLayout
# QWidget, pamata Qt vizuālais elements
# QVBoxLayout, vertikāls izkārtojums widgetiem

from PySide6.QtCore import QTimer
# Qt taimeris periodiskai funkcijas izsaukšanai while True vietā

from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg as Canvas
# matplot lib zina ka uzzimet figuras, bet nezina kur radit
# Qt zina ka paradīt zimētās figūras, bet neprot tās zīmēt, Canvas izmanto kā tiltu starp abiem

from matplotlib.figure import Figure
# Figure – matplotlib figūra (konteiners kurā liek visu nepieciešamo grafikam, tas ir kā lapa uz kuras zimē grafiku)

class TempPlotter(QWidget):
    def __init__(self, temp_ctrl, window=30, interval_ms=1000):
                       # temp_ctrl, TemperatureController, datu avots
                       # window, cik punktus rādīt grafikā
                       # interval_ms,  atjaunošanas intervāls

        super().__init__()          # Inicializē QWidget klasi, super nozime klases veecākais, obligati pirmo izpilda

        self.temp_ctrl = temp_ctrl # Saglabā atsauci uz temperatūras kontrolieri
        self.t0 = time.time()       # Starta laiks (atskaites punkts x asij)

        # ===== bufferi (pagaidu atmiņas) =====
        self.t = deque(maxlen=window)      # Laiks (sekundes kopš starta)
        self.temp = deque(maxlen=window)   # Vidējā temperatūra (gradi C)
        self.sp = deque(maxlen=window)     # Setpoint (gradi C)
        self.pid = deque(maxlen=window)    # PID  (% jauda)

        # ===== Matplotlib + Qt inicializācija =====
        fig = Figure()              # Izveido matplotlib figūru
        self.canvas = Canvas(fig)   # Padara figūru par Qt widgetu

        # ===== Asis =====
        self.ax1 = fig.add_subplot(111)
        # Galvenā ass: laiks (x) pret temperatūru (y)

        self.ax2 = self.ax1.twinx()
        # Otrā Y ass ar to pašu X asi (PID %)

        # ===== Līniju izveidošana =====
        (self.l_temp,) = self.ax1.plot([], [], "r-", label="Temp")
        # vidējās temperatūras līnija (sarkana)

        (self.l_sp,) = self.ax1.plot([], [], "k--", label="Setpoint")
        # setpoint līnija (melna, raustīta)

        (self.l_pid,) = self.ax2.plot([], [], "b-", label="PID")
        # PID jaudas līnija (zila, %)

        # ===== Asu apraksti =====
        self.ax1.set_xlabel("Laiks, [s]")   # X ass – laiks sekundēs
        self.ax1.set_ylabel("Vidējā temperatūra, °C")      # Kreisā Y ass – temperatūra
        self.ax2.set_ylabel("PID izejas jauda, %")       # Labā Y ass – PID jauda procentos

        self.ax1.grid(True, alpha=0.3)
        # Režģis temperatūras asij

        # ===== Leģendas =====
        self.ax1.legend(loc="upper left")
        # Temp + Setpoint leģenda

        self.ax2.legend(loc="upper right")
        # PID leģenda

        # ===== Qt layout =====
        lay = QVBoxLayout(self)     # Vertikāls izkārtojums šim widgetam
        lay.addWidget(self.canvas)  # Ieliek grafiku widgetā

        # ===== Taimeris =====
        self.timer = QTimer(self)           # Qt taimeris
        self.timer.timeout.connect(self._tick)
        # Katru timeout izsauc _tick()

        self.timer.start(interval_ms)
        # Sāk grafika atjaunošanu

    def _tick(self):
        """
        periodiski izsaukta funkcija:
        - nolasa datus no TemperatureController
        - pievieno tos buferiem (pagaidu atminas)
        - atjauno grafiku
        """
        avg = self.temp_ctrl.last_avg
        # Pēdējā vidējā temperatūra

        out = self.temp_ctrl.last_pid_output
        # Pēdējā PID izeja (%)

        sp = getattr(self.temp_ctrl, "setpoint", None)
        # Setpoint

        # Ja dati vēl nav gatavi, neko nedara
        if avg is None or out is None or sp is None:
            return

        # ===== Pievieno jaunākos punktus =====
        self.t.append(time.time() - self.t0)
        # laiks sekundēs kopš starta

        self.temp.append(float(avg))   # Temperatūra
        self.sp.append(float(sp))      # Setpoint
        self.pid.append(float(out))    # PID izeja

        x = list(self.t)
        # Matplotlib izmanto list zimesanai

        # ===== Atjauno līniju datus =====
        self.l_temp.set_data(x, list(self.temp))
        self.l_sp.set_data(x, list(self.sp))
        self.l_pid.set_data(x, list(self.pid))

        # ===== asu pārrēķināšana =====
        self.ax1.relim()
        self.ax1.autoscale_view()
        # Pielāgo temperatūras asi

        self.ax2.relim()
        self.ax2.autoscale_view()
        # Pielāgo PID asi

        # ===== Grafika pārzīmēšana =====
        self.canvas.draw_idle()
        # pieprasa pārzīmēt grafiku
