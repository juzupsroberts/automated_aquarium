from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QLabel, QSpinBox,
    QPushButton, QCheckBox, QFrame, QDoubleSpinBox
)
from PySide6.QtCore import Qt
from config import DEF_PID_SETPOINT


class ConfigDialog(QDialog):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Sistēmas konfigurācija")
        # ===== LOGA PAMATIESTATĪJUMI =====
        # Galvenais konteiners: minimāla atkāpe no kreisās malas
        main_layout = QVBoxLayout()
        main_layout.setSpacing(0)                 # spacing starp sadaļām kontrolēsim ar addSpacing()
        main_layout.setContentsMargins(10, 6, 6, 6)
        self.setLayout(main_layout)
        self.setMaximumSize(330, 440)
        self.setMinimumSize(330, 440)


    # ===== BAROŠANA =====
        feed_section = QVBoxLayout()
        feed_section.setSpacing(2)
        feed_section.setContentsMargins(2, 2, 2, 2)
        # Barošanas ieslēgšana,izslēgšana
        self.enable_feed = QCheckBox("Barošana")
        self.enable_feed.setChecked(True)
        self.enable_feed.setStyleSheet("font-weight: bold;")
        feed_section.addWidget(self.enable_feed)

        # Zivju skaita ievade
        self.fish_input = QSpinBox()
        self.fish_input.setRange(1, 50)
        self.fish_input.setValue(5)
        self.fish_input.setFixedWidth(80)

        # Barošanas intervāls sekundēs
        self.feed_interval = QSpinBox()
        self.feed_interval.setRange(1, 3600)
        self.feed_interval.setValue(10)
        self.feed_interval.setFixedWidth(80)

        feed_section.addWidget(QLabel("Zivju skaits"))
        feed_section.addWidget(self.fish_input)
        feed_section.addWidget(QLabel("Barošanas intervāls (sekundēs)"))
        feed_section.addWidget(self.feed_interval)

        main_layout.addLayout(feed_section)
        main_layout.addSpacing(10)
        main_layout.addWidget(self._separator())
        main_layout.addSpacing(10)

        self.enable_feed.toggled.connect(self.fish_input.setEnabled)
        self.enable_feed.toggled.connect(self.feed_interval.setEnabled)
        self.fish_input.setEnabled(self.enable_feed.isChecked())
        self.feed_interval.setEnabled(self.enable_feed.isChecked())

    # ===== ŪDENS MAIŅA =====
        water_section = QVBoxLayout()
        water_section.setSpacing(2)
        water_section.setContentsMargins(0, 0, 0, 0)
        # Ūdens maiņas ieslēgšana, izslēgšana
        self.enable_water = QCheckBox("Ūdens maiņa")
        self.enable_water.setChecked(True)
        self.enable_water.setStyleSheet("font-weight: bold;")
        water_section.addWidget(self.enable_water)

        # Ūdens maiņas intervāls
        self.wait_time = QSpinBox()
        self.wait_time.setRange(1, 3600)
        self.wait_time.setValue(20)
        self.wait_time.setFixedWidth(80)

        water_section.addWidget(QLabel("Ūdens maiņas intervāls (sekundēs)"))
        water_section.addWidget(self.wait_time)

        main_layout.addLayout(water_section)
        main_layout.addSpacing(10)
        main_layout.addWidget(self._separator())
        main_layout.addSpacing(10)

        # Ievades lauks aktīvs tikai, ja ūdens maiņa ieslēgta ar ķeksīti
        self.enable_water.toggled.connect(self.wait_time.setEnabled)
        self.wait_time.setEnabled(self.enable_water.isChecked())

    # ===== TEMPERATŪRA =====
        temp_section = QVBoxLayout()
        temp_section.setSpacing(2)
        temp_section.setContentsMargins(0, 0, 0, 0)

        # Temperatūras regulācijas ieslēgšanqa, izslēgšana
        self.enable_temp = QCheckBox("Temperatūra (PID)")
        self.enable_temp.setChecked(True)
        self.enable_temp.setStyleSheet("font-weight: bold;")
        temp_section.addWidget(self.enable_temp)
        # Vēlamā temperatūra (PID setpoint)
        self.temp_setpoint = QDoubleSpinBox()
        self.temp_setpoint.setRange(18.0, 30.0)
        self.temp_setpoint.setDecimals(1)
        self.temp_setpoint.setSingleStep(0.5)
        self.temp_setpoint.setValue(DEF_PID_SETPOINT)
        self.temp_setpoint.setFixedWidth(80)

        temp_section.addWidget(QLabel("Vēlamā ūdens temperatūra (°C)"))
        temp_section.addWidget(self.temp_setpoint)

        main_layout.addLayout(temp_section)
        main_layout.addSpacing(10)
        main_layout.addWidget(self._separator())
        main_layout.addSpacing(10)

        self.enable_temp.toggled.connect(self.temp_setpoint.setEnabled)
        self.temp_setpoint.setEnabled(self.enable_temp.isChecked())

    # ===== APGAISMOJUMS =====
        light_section = QVBoxLayout()
        light_section.setSpacing(2)
        light_section.setContentsMargins(0, 0, 0, 0)

        self.enable_light = QCheckBox("Apgaismojums")
        self.enable_light.setChecked(True)
        self.enable_light.setStyleSheet("font-weight: bold;")
        light_section.addWidget(self.enable_light)

        main_layout.addLayout(light_section)

        # Neliela atstarpe pirms pogas (bez separatora, lai apakša neizskatās pārblīvēta)
        main_layout.addSpacing(14)

    # ===== START =====
        start_btn = QPushButton("Startēt sistēmu")
        start_btn.setDefault(True)
        start_btn.clicked.connect(self.accept)
        start_btn.setFixedHeight(32)
        main_layout.addWidget(start_btn)

    # ===== DAĻU ATDALĪŠANA (LĪNIJA) =====
    def _separator(self):
        line = QFrame()
        line.setFrameShape(QFrame.HLine)
        line.setFrameShadow(QFrame.Sunken)
        return line

    # ===== KONFIGURĀCIJAS VĒRTĪBU IEGŪŠANA =====
    def get_values(self): # atgriež visas lietotāja ievadītās konfigurācijas vērtības
        return {
            "fish_count": self.fish_input.value(),
            "feed_interval": self.feed_interval.value(),
            "wait_time": self.wait_time.value(),
            "enable_feed": self.enable_feed.isChecked(),
            "enable_water": self.enable_water.isChecked(),
            "enable_temp": self.enable_temp.isChecked(),
            "temp_setpoint": float(self.temp_setpoint.value()),
            "enable_light": self.enable_light.isChecked(),
        }
