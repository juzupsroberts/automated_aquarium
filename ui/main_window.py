from PySide6.QtWidgets import (
    QWidget, QLabel, QVBoxLayout, QHBoxLayout, QGroupBox
)
from PySide6.QtCore import QTimer, Qt


class MainWindow(QWidget):
    def __init__(self, feeding_ctrl, water_ctrl, temp_ctrl, light_status, system):
        super().__init__()

        self.feeding_ctrl = feeding_ctrl
        self.water_ctrl = water_ctrl
        self.temp_ctrl = temp_ctrl
        self.light_status = light_status
        self.system = system

        self.setWindowTitle("Automatiskā Akvārija Sistēma - Statuss")
        self.setFixedSize(450, 600)
        self.resize(450, 600)

    # ===== FEED STATUS =====
        feed_box = QGroupBox("BAROŠANA")
        feed_box.setFixedHeight(110)
        self.feed_status_lbl = QLabel("<b>Statuss</b>: ---")
        self.feed_level_lbl = QLabel("<b><b>Barības līmenis</b></b>: ---")

        feed_layout = QVBoxLayout() # viens zem otra
        feed_layout.addWidget(self.feed_status_lbl) # statuss pirma rindā
        feed_layout.addWidget(self.feed_level_lbl)
        feed_box.setLayout(feed_layout) # izkārtojums šim logam

    # ===== WATER STATUS =====
        water_box = QGroupBox("ŪDENS MAIŅA")
        water_box.setFixedHeight(110)
        self.water_status_lbl = QLabel("<b>Statuss</b>: ---")
        self.pump_status_lbl = QLabel("<b>Sūknis</b>: ---")
        self.next_cycle_lbl = QLabel("<b>Jauns cikls pēc</b>: --- s")

        water_layout = QVBoxLayout()
        water_layout.addWidget(self.water_status_lbl)
        water_layout.addWidget(self.pump_status_lbl)
        water_layout.addWidget(self.next_cycle_lbl)
        water_box.setLayout(water_layout)
        
    # ===== LEAK STATUS ======
        leak_box = QGroupBox("NOPLŪDE")
        leak_box.setFixedHeight(70)
        self.leak_status_lbl = QLabel("<b>Statuss</b>: NONE")

        leak_layout = QVBoxLayout()
        leak_layout.addWidget(self.leak_status_lbl)
        leak_box.setLayout(leak_layout)       

    # ===== TEMPERATURE =====
        temp_box = QGroupBox("TEMPERATŪRA")
        temp_box.setFixedHeight(110)

        self.temp_avg_lbl = QLabel("Vidējā temperatūra: --- °C")
        self.temp_sep_lbl = QLabel("|")
        self.temp_set_lbl = QLabel("Vēlamā temperatūra: --- °C")
        self.temp_pid_lbl = QLabel("<b>PID jauda</b> --- %")

        row = QHBoxLayout()
        row.addWidget(self.temp_avg_lbl)
        row.addWidget(self.temp_sep_lbl)
        row.addWidget(self.temp_set_lbl)
        row.addStretch(1)  # lai viss paliek pa kreisi

        temp_layout = QVBoxLayout()
        temp_layout.addLayout(row)
        temp_layout.addWidget(self.temp_pid_lbl)
        temp_box.setLayout(temp_layout)



    # ===== LIGHT =====
        light_box = QGroupBox("APGAISMOJUMS")
        light_box.setFixedHeight(110)
        self.light_state_lbl = QLabel("<b>Stāvoklis</b>: ---")
        self.light_level_lbl = QLabel("<b>Filtrētā vērtība</b>: ---")
        
        light_layout = QVBoxLayout()
        light_layout.addWidget(self.light_state_lbl)
        light_layout.addWidget(self.light_level_lbl)
        light_box.setLayout(light_layout)

    # ===== MAIN LAYOUT =====
        main_layout = QVBoxLayout()
        main_layout.addWidget(feed_box)
        main_layout.addSpacing(12)
        
        main_layout.addWidget(water_box)
        main_layout.addSpacing(12)
        
        main_layout.addWidget(leak_box)
        main_layout.addSpacing(12)
        
        main_layout.addWidget(temp_box)
        main_layout.addSpacing(12)
        
        main_layout.addWidget(light_box)
        main_layout.addSpacing(10)

        self.setLayout(main_layout)

    # ===== UPDATE TIMER =====
        self.timer = QTimer()
        self.timer.timeout.connect(self.update_status)
        self.timer.start(500)  # UI refresh only

    def update_status(self): # galvena statusu loga atjaunosanas funkcijas definesana
        
    # ===== BAROSANA =====
        if not self.feeding_ctrl.enabled:
            self.feed_status_lbl.setText("<b>Statuss</b>: DARBĪBA ATSLĒGTA")
        elif self.feeding_ctrl.last_error_time is not None:
            self.feed_status_lbl.setText("<b>Statuss</b>: GAIDA BARĪBAS UZPILDI!")
        else:
            self.feed_status_lbl.setText("<b>Statuss</b>: DARBĪBA AKTĪVA")

        if self.feeding_ctrl.last_distance is not None:
            self.feed_level_lbl.setText(
                f"<b>Barības līmenis</b>: {self.feeding_ctrl.last_distance:.2f} cm"
            )
        else:
            self.feed_level_lbl.setText("<b>Barības līmenis</b>: ---")

    # ===== UDENS =====
        self.water_status_lbl.setText(f"<b>Statuss</b>: {self.water_ctrl.state_lv()}")
        self.pump_status_lbl.setText(f"<b>Sūknis</b>: {self.water_ctrl.pump_mode}")
        
        rem = self.water_ctrl.wait_remaining_time()  # no iepriekšējās metodes
        if rem is None:
            self.next_cycle_lbl.setText("<b>Jauns cikls pēc</b>: --- s")
        else:
            self.next_cycle_lbl.setText(f"<b>Jauns cikls pēc</b>: {rem} s")

    
    # ===== NOPLUDE ======
    
        status, seconds = self.system.get_leak_ui_status()

        if status == "TĪRA!":
            self.leak_status_lbl.setText(
                f"<b>Statuss</b>: TĪRA ({seconds}s)"
            )
        else:
            self.leak_status_lbl.setText(
                f"<b>Statuss</b>: {status}"
            )
         

        # ===== TEMPERATURA =====
        if not self.temp_ctrl.enabled:
            self.temp_avg_lbl.setText("<b>Vidējā temperatūra</b> : DARBIBA ATSLEGTA")
            self.temp_set_lbl.setText(f"<b>Vēlamā temperatūra</b> : {self.temp_ctrl.setpoint:.1f} °C")
            self.temp_pid_lbl.setText("<b>PID jauda</b> --- %")
        else:
            avg = self.temp_ctrl.last_avg
            if avg is None:
                self.temp_avg_lbl.setText("<b>Vidējā temperatūra</b> : --- °C")
                self.temp_pid_lbl.setText("<b>PID jauda</b> 0.0 %")
            else:
                self.temp_avg_lbl.setText(f"<b>Vidējā temperatūra</b> : {avg:.2f} °C")
                self.temp_pid_lbl.setText(f"<b>PID jauda</b> {self.temp_ctrl.last_pid_output:.1f} %")
            self.temp_set_lbl.setText(f"<b>Vēlamā temperatūra</b> : {self.temp_ctrl.setpoint:.1f} °C")

        # ===== APGAISMOJUMS =====
        if self.light_status and self.light_status.state:
            self.light_state_lbl.setText(f"<b>Statuss</b>: {self.light_status.state}")
        else:
            self.light_state_lbl.setText("<b>Statuss</b>: ---")

        if self.light_status and self.light_status.filtered is not None:
            self.light_level_lbl.setText(f"<b>Filtrēta vērtiba</b>: {self.light_status.filtered:.1f}")
        else:
            self.light_level_lbl.setText("<b>Filtrēta vērtiba</b>: ---")


    def closeEvent(self, event):
        print("[UI] Window closed")
        self.timer.stop()
        event.accept()