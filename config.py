# ==============================
# SPI / ADC (MCP3008)
# ==============================
SPI_BUS = 0
SPI_DEVICE = 0

ADC_LIGHT_CH = 0   # S0 – gaismas sensors
ADC_LEAK_CH  = 1   # S1 – noplūdes sensors
ADC_MAX_VALUE = 1023   # <-- TRŪKA (vajadzīgs normalizācijai)

# ==============================
# Leak sensor parametri
# ==============================
LEAK_THRESHOLD = 400      # kritiskā vērtība
LEAK_HOLD_TIME = 2.5      # cik ilgi jābūt mitram (s)
LEAK_RESET_TIME = 2.0     # cik ilgi sausam, lai resetotos

# ==============================
# GPIO PINS (BCM)
# ==============================
MIN_PIN    = 16   # min ūdens līmenis
MAX_PIN    = 20   # max ūdens līmenis
PUMP_PIN   = 26   # sūknis
BUZZER_PIN = 12   # buzzer
HEATER_PIN = 27   # sildītāja relejs
LED_PWM_PIN = 13  # LED PWM indikators
SERVO_PIN = 17
TRIG_PIN = 23     #ultrasonic
ECHO_PIN = 24     #ultrasonic
LED_PIN = 18      #LEDS pin
KILL_PIN = 21

#====== KILL SWITCH ======
KILL_DEBOUNCE = 0.3

# ===== SERVO =====
SERVO_FREQ = 50
OPEN_DUTY = 90
CLOSE_DUTY = 10

FEED_TIME_PER_FISH = 0.2  # sekundes uz 1 zivi

# ===== ULTRASONIC =====

MAX_DISTANCE = 15.0      # cm – ja lielāks, uzskatām ka NAV barības
SAMPLES_COUNT = 5   #mērījumi vienā ciklā
REPORT_INTERVAL = 10

# ===== INTERVALI =====
MEASURE_INTERVAL = 5    # s

# ==============================
# IR slot sensoru loģika
# ==============================

BLOCKED = 1       # 1 = stars pārtraukts

# ==============================
# Ūdens maiņas laiki
# ==============================
SWITCH_TIME = 3.0        # pauze starp DRAIN → FILL
LOOP_DELAY = 1.2        # galvenā cikla solis
LEVEL_CONFIRM_TIME = 0.5 # cik ilgi līmenim jābūt sasniegtam

# ==============================
# Drošības limiti (sekundēs)
# ==============================
MAX_WAIT_TIME  = 10
MAX_DRAIN_TIME = 10
MAX_FILL_TIME  = 10

# ==============================
# TEMPERATURE (DS18B20)
# ==============================
SENSOR_MAP = {
    "temp_1": "28-2440e20264ff",
    "temp_2": "28-3e43e20264ff",
    "temp_3": "28-f51ae20264ff",
}

# ==============================
# LED PWM
# ==============================
LED_PWM_FREQ = 800   # 1 kHz – optimāls LED + PID

# ==============================
# PID (LED indikators + heater loģika)
# ==============================
DEF_PID_SETPOINT = 24   # default mērķa temperatūra

PID_KP = 15.0
PID_KI = 0.1
PID_KD = 0.02


# ==============================
# Loop timing
# ==============================
LOOP_DT = 1.5   # cik bieži atjauno PID (sekundēs)

# ===== LIGHT SENSOR =====
LIGHT_READ_INTERVAL = 2  # sekundes

# ===== LED STRIP =====
LED_COUNT = 6
LED_FREQ_HZ = 800000
LED_DMA = 10
LED_BRIGHTNESS = 120
LED_INVERT = False
LED_CHANNEL = 0

# ===== COLORS =====
COLOR_MORNING = (255, 180, 80)#oranziga rta nokrasa
COLOR_DAY     = (180, 220, 255)#gaisa, zila nokrasa
COLOR_EVENING = (255, 100, 60) #sarkaniga nokrasa
COLOR_NIGHT   = (0, 0, 0)

# ===== Tresholds =====
NIGHT_TRESH = 380
MORNING_TRESH = 450
EVENING_TRESH = 500
DAY_START_TRESH = 750

# ===== Gammas korekcija =====
GAMMA = 2.2

# ===== DEBUG state =====
DEBUG = True


