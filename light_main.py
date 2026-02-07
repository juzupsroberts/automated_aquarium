import time                      # Laika funkcijas (sleep, ciklu aizture)
import mysql.connector           # MySQL savienojums ar datubāzi
from datetime import datetime    # datuma/laika objekti (timestamp DB)

from sensors.light_sensor import read_adc
# Funkcija, kas nolasa ADC kanālu (gaismas sensors)

from filters.kalman_filter import KalmanFilter
# Kalman filtra klases importēšana (mērījumu trokšņa samazināšanai)

from actuators.lighting import (
    init_lighting,               # Inicializē LED / apgaismojuma sistēmu
    set_lighting,                # Uzstāda apgaismojuma stāvokli
    lights_off,                  # Izslēdz gaismas
    get_current_state             # Atgriež esošo gaismas režīmu
)

from config import *
# Projekta konfigurācijas vērtību importēšana

# ===== DB =====
db = mysql.connector.connect(
    host="iot01.its.liepu.edu.lv",  # DB servera adrese
    user="iot01",                   # lietotājvārds
    passwd="KeuCO5hWe1LCXgr",       # Parole
    database="iot01",               # Datubāzes nosaukums
    autocommit=True                # Izmaiņas saglabājas uzreiz
)

cur = db.cursor()                  # Kursors SQL komandu izpildei

cur.execute("""
    CREATE TABLE IF NOT EXISTS light_value (
        id INT AUTO_INCREMENT PRIMARY KEY,
        ts DATETIME NOT NULL,
        raw INT NOT NULL,
        filtered FLOAT NOT NULL)
""")
db.commit()                         # Apstiprina tabulas izveidi

print("[DB] light_value table ready")

cur.execute("SELECT COUNT(*) FROM light_value")
print("Records:", cur.fetchone()[0])
# Izdrukā, cik ieraksti jau ir tabulā

# ===== INIT =====
print("[LIGHT] System starting...")
init_lighting()                    # Inicializē LED / PWM / GPIO

# lēcienu 'spike' filtrēšana
MAX_STEP = 80                      # Maksimālā pieļaujamā izmaiņa vienā solī
prev_raw_limit = None              # Iepriekšējā ierobežotā ADC vērtība, definēšana un sākuma vērtība

def limit_step(raw, prev):
    # Funkcija, kas ierobežo pēkšņus ADC lēcienus
    if prev is None:
        return raw                 # Pirmajā ciklā neko neierobežo
    return prev + max(
        -MAX_STEP,                 # Maksimālais kritums
        min(MAX_STEP, raw - prev)  # Maksimālais pieaugums
    )

kalman = KalmanFilter()
# Izveido Kalman filtra objektu ar iekšējo stāvokli

print("[LIGHT] Light control + DB logging active")

# ===== MAIN LOOP =====
try:
    while True:                    # nepārtraukts sistēmas cikls
        now = datetime.now()       # Pašreizējais laiks DB ierakstam

        raw = read_adc(ADC_LIGHT_CH)
        # Nolasa nefiltrētu gaismas sensora ADC vērtību

        raw_limited = limit_step(raw, prev_raw_limit)
        # Ierobežo straujas izmaiņas

        prev_raw_limit = raw_limited
        # Saglabā pēdējo ierobežoto vērtību nākamajam ciklam

        filtered = kalman.update(raw_limited)
        # Kalman filtrs izlīdzina signālu

        # ===== GAISMAS KONTROLES =====
        set_lighting(filtered)
        # pēc filtrētās vērtības iestata apgaismojuma režīmu, stāvokli

        print(f"LIGHT {filtered:.1f} {get_current_state()}", flush=True)
        # šī rinda ir svarīga - main.py 99 rindiņa (parādas atslēgvārds LIGHT ko tad nolasa un tālāk apstrādā IPC)
        # Izdrukā esošo gaismas līmeni un stāvokli (flush nozime, ka print uzreiz redzams)

        # vērtību ierakstīšana datu bāzē
        cur.execute(
            "INSERT INTO light_value (ts, raw, filtered) VALUES (%s, %s, %s)",
            (now, raw, filtered)   # Saglabā tīro un filtrēto vērtību
        )

        time.sleep(LIGHT_READ_INTERVAL)
        # nogaidīšana starp nolasījumiem

except KeyboardInterrupt:
    print("[LIGHT] Stopping...")
finally:
    lights_off()                   # izslēdz gaismas
