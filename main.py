import sys, time, threading                                 # sistēmas argumenti, laiks, pavedieni (threading)
import RPi.GPIO as GPIO                                     # GPIO kontrole Raspberry Pi
from PySide6.QtWidgets import QApplication, QDialog         # Qt aplikācijas pamats
from PySide6.QtCore import QTimer, QProcess                 # taimeri un ārējie paralēlie procesi (light_main.py)

from ui.main_window import MainWindow                       # galvenais UI logs. Statusa logs. Importē klasi
from ui.config_dialog import ConfigDialog                   # Sakuma konfiguracijas logs. Klases importešana
from config import *                                        # visi konfigurācijas parametri (pini, PID koeficienti, sakuma vertibas, robežvertibas, delay, u.c.)

from controllers.feeding_controller import FeedingController    # barošanas loģika, klases importēšana
from controllers.water_controller import WaterController        # ūdens maiņas loģika, līmeņa kontrole. Klases importēšana
from controllers.temp_controller import TemperatureController   # temperatūras kontrole (PID algoritms). Klases importēšana

from sensors.IR_sensor import IRSensor      # ūdens līmeņa sensoru klases importēšana
from actuators.pump import Pump             # ūdens sūknis
from actuators.heater import Heater         # sildītājs
from actuators.led_pwm import LedPWM        # sildītāja jaudas attēlošanai paradzētās led (ar pwm) Klases importēšana

from temp_plotter import TempPlotter        # temperatūras un PID algoritma attēlošana. grafika klases importēšana

from system_manager import SystemManager    # centrālais sistēmas vadītājs. koordinē moduļu darbību, nodrošina savstarpēju loģiku un secību
from feed_db import ensure_table            # inicializē DB tabulu

GPIO.setmode(GPIO.BCM)                      # izmanto BCM numerāciju GPIO piniem
GPIO.setwarnings(False)                     # izslēdz GPIO brīdinājumus terminālī

app = QApplication(sys.argv)                # inicializē Qt aplikāciju
window = None                               # definē sākuma vērtību galvenā loga mainīgajam 'window'

# ===== Pinu definējumi mainīgajos =====
min_level = IRSensor(MIN_PIN)               # minimālā ūdens līmeņa sensors, tiek nodots pin numurs mainīgajā
max_level = IRSensor(MAX_PIN)               # maksimālā ūdens līmeņa sensors, tiek nodots pin numurs mainīgajā
pump = Pump(PUMP_PIN)                       # sūknis, tiek nodots pin numurs mainīgajā

heater_pin = Heater()                       # sildītājs, tiek nodots pin numurs mainīgajā
temp_led = LedPWM(LED_PWM_PIN)              # PWM led lampiņas indikators, tiek nodots pin numurs mainīgajā, šeit izmantots (pigpio)

plotter = None                              # temperatūras grafika mainīgā sākuma vērtība

# ===== Sakuma kofigurācijas logs ======

dlg = ConfigDialog()                         # izveido konfigurācijas dialoga logu
if dlg.exec() != QDialog.Accepted:           # ja lietotājs neapstiprina konfigurāciju un aizver to ar krustiņu
    sys.exit(0)                              # programma netiek palaista un tiek izbeigta
cfg = dlg.get_values()                       # saglabā konfigurācijā ievadītās vērtības vārdnīcā 'cfg'

# ===== CONTROLLERS =====
feeding_ctrl = FeedingController(            # izveido barošanas sistēmas kontrolieri - objekts 'feeding_ctrl' (kas glabā barošanas stāvokli, skaitu, izpilda servo darbību, ļauj barošanu ieslēgt vai izslēgt). Zemāk nodoti parametri klasei "Klase(a, b, c, d)"
    cfg["fish_count"],                       # ievadītais zivju/ūdens dzīvnieku skaits no konfigurācijas
    cfg["feed_interval"]                     # ievadītais barošanas intervāls no konfigurācijas
)
water_ctrl = WaterController(                # izveido ūdens līmeņa kontroles sistēmas kontrolieri - zemāk nodoti parametri klasei "Klase(a, b, c, d)"
    min_level,                               # minimālā ūdens līmeņa sensors
    max_level,                               # maksimālā ūdens līmeņa sensors
    pump,                                    # sūknis
    cfg["wait_time"]                         # gaidīšanas laiks starp ciklu
)
system = SystemManager(
    feeding_ctrl,                            # barošanas kontrolieris
    water_ctrl,                              # ūdens kontrolieris
    pump                                     # sūknis avārijas gadījumiem
)

if not cfg["enable_feed"]:                   # ja barošana konfigurācijā atslēgta
    feeding_ctrl.disable()                   # barošanas kontrolieris tiek izslēgts
if not cfg["enable_water"]:                  # ja ūdens sistēma atslēgta konfigurācijā
    water_ctrl.disable()                     # ūdens kontrolieris tiek izslēgts

temp_ctrl = TemperatureController(           # izveido objektu, kuram piesaista klasi ar parametriem
    sensor_map=SENSOR_MAP,                   # temperatūras sensoru adreses
    heater=heater_pin,                       # sildītāja pin
    led=temp_led,                            # LED PWM indikatora pin
    pid_params=(PID_KP, PID_KI, PID_KD),     # PID algoritma regulācijas koeficienti
    default_setpoint=DEF_PID_SETPOINT        # noklusējums, vēlamās temperatūras uzstādījums
)

light_process = QProcess()                   # izveido Qt procesa objektu. atsevišķs process gaismu sistēmai. Light_main.py
light_process.setProcessChannelMode(         # nosaka, kā Qt apstrādās ārēja procesa, šij gadījumā light_main.py, izvades kanālus (printi un erori no tā procesa)
    QProcess.MergedChannels                  # apvieno stdout( standart print() ) un stderr ( errori) vienā plūsmā
)                                            # tiek apvienoti, lai būtu sinhrona darbība, citādi viens par otru var ātrāk, vēlāk parādīties. tiek pieņemts ka rinda "if line.startswith("LIGHT ")"nāk pareizā secībā
                                             # stavoklis atbilst pēdējai vērtībai. ja nav apvienoti, tad error var ielīst pa vidu un tad UI uz brīdi var rādīt nepareizu stāvokli, veidojot kļūdainu situāciju.
class LightStatus:
    def __init__(self):                      # inicializē klases metodi, konstruktors / self ir izmantojama atsauce, lai piekļūtu objekta iekšējiem mainīgajiem, definētajām metodem/funkcijām
        self.filtered = None                 # filtrētā gaismas sensora sākuma vērtība
        self.state = "Nav noteikts"          # gaismas stāvokļa sākuma teksts
light_status = LightStatus()                 # objekts ko UI nosūtīs uz MainWindow apgaismojuma statusa attēlošanai

def start_light_process():
    light_process.start(
        sys.executable,                      # nodrošina ka ārējais python fails/process tiek palaists ar to pašu python interpretētāju/versiju un vidi kā galvenā programma, lai nebūtu kļūdas
        ["light_main.py"]                    # palaiž gaismas vadības kodu
    )
# DATU APSTRĀDE: starpprocesu komunikācija / InterProcess Communication (IPC).
def on_light_out():                             # definē metodi, kas nolasa visu kas līdz šim izdrukāts ārējā procesā (light_main).
    data = bytes(                               # bytes funkcija pārveido nolasīto QtByteArray (nāk no Qt C++) bitu virkni uz parastu Pitona bitu virkni. Python nesaprot ko darīt ar QByteArray. Qt ir C++ biblioteka
        light_process.readAllStandardOutput()   # nolasa gaismas procesa izvadi
    ).decode(errors="replace")                  # decode() pārveido baitus uz tekstu (string), errors replace nozime, ja gadijumā ir bojāts kāds simbols, neaizver ciet, bet tad aizvieto ar simbolu <?>.
    for line in data.splitlines():              # sadala tekstu pa rindām, un tad katru rindu apstrādā atsevišķi. To dara jo vienā lasījumā no izvades, var ienākt vairākas rindas
        if line.startswith("LIGHT "):           # filtrē un tālāk izmanto tikai izvadi kura sākas ar LIGHT (light_main.py ir šis prints). Visu pārējo ignorē
            parts = line.split(maxsplit=2)      # maxsplit nozīmē, ka dala maksimums tikai 2 atstarpes , piemēram,  (LIGHT <filtered> <state>) ->  LIGHT |(1. dalīšana) 652.3 |(2. dalīšana) "DAY" (viss vairs nedala),
                                                #  šeit '|' ir tās dalīšanas vietas, atstarpes. Rezultāts ["LIGHT", "652.3", "DAY"]
            if len(parts) == 3:                  # pārbauda vai tiešām sadalīja 3 daļās, ja nē tad to ignorē
                try:
                    light_status.filtered = float(parts[1])      # saglabā filtrēto vērtību, tai iedot arī datu tipu, jo decimālskaitlis.
                    light_status.state = parts[2]                # saglabā gaismas stāvokli
                except Exception:
                    pass                                         # ignorē kļūdainus datus

light_process.readyReadStandardOutput.connect(on_light_out)      # izsauc iepriekš definēto metodi, lai nolasītu ārējā procesa izdrukas un tās pārveidotu

# ===== TEMP THREAD =====
# threading ir paralēla izpildes plūsma šajā pašā python procesā. Dalas ar tiem pašiem mainīgiem un atmiņu
stop_temp = threading.Event()       # izsaucams notikums temperatūras pavediena apturēšanai.

def temp_loop(ctrl, stop_event):    # funkcija kuru izpilda pavediens/threading
    while not stop_event.is_set():  # cikls darbojas, kamēr nav stop signāla .is_set() to pārbauda
        try:
            ctrl.step()  # svarīgākā šī thread rindiņa, te tiek izsaukta visa temperatūras sistēmas loģika (klase TemperatureController)
        except Exception as e:
            print("[TEMP] ERROR", repr(e), flush=True)  # kļūdu izdruka, flush nodrošina ka error tiek izvadīts uzreiz
        time.sleep(LOOP_DT)           # šis sleep nosaka pauzi starp temperatūras regulācijām

if not cfg.get("enable_temp", True):  # ja temperatūras kontrole atslēgta
    temp_ctrl.enabled = False         # deaktivizē temperatūras kontrolieri
else:
    temp_ctrl.set_setpoint(
        cfg.get("temp_setpoint", DEF_PID_SETPOINT)  # uzstāda temperatūras setpoint
    )

temp_thread = threading.Thread(
    target=temp_loop,             # funkcija, ko izpilda threading
    args=(temp_ctrl, stop_temp),  # nodod kontrolieri un stop event
    daemon=True                   # threading beidzas ar programmu, jo true.
)                                 # Ja butu false, tad turpinatu darbibu, pat ja main tiek apturets

temp_thread.start()               # startē temperatūras threading

def start_system():
    global window, plotter  # global nodrošina, ka nepazūd no atmiņas
    print("Sistēma sāk darbību")
    window = MainWindow(    # tiek izveidots galvenais UI logs
        feeding_ctrl,       # barošanas statuss UI
        water_ctrl,         # ūdens statuss UI
        temp_ctrl,          # temperatūras statuss UI
        light_status,       # gaismas statuss UI
        system              # sistēmas vadība
    )
    window.show()           # parāda galveno statusa logu

    if cfg.get("enable_temp", True):     # ja temperatūra ieslēgta, tad:
        plotter = TempPlotter(temp_ctrl) # izveido temperatūras grafiku
        plotter.show()                   # parāda temperaturas grafiku

    system.start(150)                    # startē sistēmas ciklu ar 150 ms nogaidīsanu

ensure_table()                           # nodrošina DB tabulas eksistenci
print("[DB] Feeding atskaites tabula gatava")

def startup_sequence():                  # izveido sistēmas palaišanas secību
    print("Sistēma palaista...")

    if cfg.get("enable_light", True):    # ja gaismas sistēma ieslēgta
        start_light_process()            # palaiž gaismas procesu
    QTimer.singleShot(                   # vienreizēja darbība pēc 1 sekundes
        1000,
        lambda: print("[SYSTEM] Sistema sak darbibu pec 3 sekundem...")
        # lambda, ļauj ielikt īsu funkciju bez define. Pyside Dokumentacija singleShot prasa (delay_ms, callback)
        # nav jadefine tas callback un pec tam jaaizsauc.
    )
    QTimer.singleShot(
        5000,
        start_system  # pēc 5 sekunžu aiztures startē visu sistēmu
    )
startup_sequence()    # izpilda palaišanas secību

cleaned = False       # aizsardzība pret dubultu cleanup
def cleanup():
    global cleaned
    if cleaned:
        return
    cleaned = True

    print("[SYSTEM] Shutting down")

    # apstādina temp thread
    stop_temp.set()  # signalizē temperatūras pavedienam apstāties
    # apstādina gaismu
    try:
        if light_process.state() != QProcess.NotRunning:
            light_process.terminate()
            if not light_process.waitForFinished(1500):
                light_process.kill()
                light_process.waitForFinished(1500)
    except Exception:
        pass

    # apstādina pārējo
    try:
        system.running = False  # aptur sistēmas loģiku
        system.timer.stop()  # apstādina QTimer ciklu
    except Exception:
        pass
    # drošs stāvoklis
    try:
        heater.off()  # izslēdz sildītāju
    except Exception:
        pass
    try:
        temp_led.cleanup()  # atbrīvo PWM
    except Exception:
        pass
    try:
        system.cleanup()  # sistēmas kopējais cleanup
    except Exception:
        pass
    try:
        GPIO.cleanup()  # atbrīvo GPIO
    except Exception:
        pass

app.aboutToQuit.connect(cleanup)  # piesaista cleanup pie programmas aizvēršanas, Qt gaida aizvēršanu, tad uzreiz izsauc cleanup
sys.exit(app.exec())  # startē Qt event loop