from sensors.temperature import TemperatureSensor
from filters.pid import PID
import time


class TemperatureController:
    def __init__(self, sensor_map, heater, led, pid_params, default_setpoint):
        # Inicializē temperatūras sensoru kontrolieri ar vairākiem sensoriem

        self.sensors = TemperatureSensor(sensor_map) # sensor_map - sensoru adreses
        self.sensors.set_resolution(10)              # Uzstāda DS18B20 izšķirtspēju uz 10 bitiem

        # palaiž PID ar parametriem (Kp, Ki, Kd) no config.py
        self.pid = PID(*pid_params) # ar * 'izpako' paku no main.py ar vertibam

        # Aktuatori
        self.heater = heater      # Sildītājs
        self.led = led            # LED PWM indikators

        # vēlamās temperatūras robeža
        self.setpoint = default_setpoint

        # Diagnostikai un UI logam
        self.last_values = {}         # pēdējās nolasītās sensoru vērtības
        self.last_avg = None          # pēdējā vidējā temperatūra
        self.last_pid_output = 0.0    # pēdējais PID aprēķinātais jaudas līmenis

        # Sistēmas stāvokļi
        self.enabled = True            # vai temperatūras kontrole ir aktīva
        self.paused = False            # pauze

    def set_setpoint(self, value: float):
        # Maina mērķa temperatūru
        self.setpoint = value
        # Restartē PID integrālo daļu, lai nerastos pārlecieni
        self.pid.reset()

    def step(self):
        # Galvenā periodiskā funkcija
        # Tiek izsaukta no SystemManager ar QTimer
        if not self.enabled or self.paused:
            return

        # Nolasa temperatūras no visiem sensoriem
        values = self.sensors.read_all()

        # Aprēķina vidējo temperatūru (ignorē bojātus vai None mērījumus)
        avg = self.sensors.average_temp(values)

        # Saglabā pēdējās vērtības
        self.last_values = values
        self.last_avg = avg

        # Ja nav derīga temperatūra
        if avg is None:
            # Drošībai
            self.heater.off()
            self.led.off()
            self.last_pid_output = 0.0
            return

        # PID regulators, algoritms aprēķina jaudas procentu
        # balstoties uz kļūdu (no setpoint atņemot avg)
        pid_power = self.pid.update(self.setpoint, avg)
        self.last_pid_output = pid_power

        # LED rāda PID jaudu procentos
        self.led.set_power(pid_power)

        # Sildītājs darbojas tikai virs minimālas jaudas
        if pid_power > 5:
            self.heater.on()
        else:
            self.heater.off()
