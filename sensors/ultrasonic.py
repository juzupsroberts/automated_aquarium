import RPi.GPIO as GPIO
import time
import statistics
from config import TRIG_PIN, ECHO_PIN, MAX_DISTANCE, SAMPLES_COUNT

GPIO.setmode(GPIO.BCM)
GPIO.setwarnings(False)

GPIO.setup(TRIG_PIN, GPIO.OUT)
GPIO.setup(ECHO_PIN, GPIO.IN)
GPIO.output(TRIG_PIN, False)
time.sleep(0.2)

def read_distance_cm():
    GPIO.output(TRIG_PIN, True)
    time.sleep(0.00001)
    GPIO.output(TRIG_PIN, False)

    start = time.time()
    timeout = start + 0.02

    while GPIO.input(ECHO_PIN) == 0:
        if time.time() > timeout:
            return None
        start = time.time()

    stop = time.time()
    timeout = stop + 0.02

    while GPIO.input(ECHO_PIN) == 1:
        if time.time() > timeout:
            return None
        stop = time.time()

    return (stop - start) * 17150

# algoritms, nolasa vismaz 3 derigas vertibas, tas sakarto augoši un paņem mediānu
def food_available():
    samples = []

    for _ in range(SAMPLES_COUNT):
        d = read_distance_cm()
        if d is not None and d <= MAX_DISTANCE: # ja nolasītā vērtība nav None un ir mazāka par robežu tad
            samples.append(d) # derīgo vērtību pievieno sarakstam
        time.sleep(0.02)

    if len(samples) >= 3: # ja sarakstā ir 3 derīgas vērtības, tad
        return True, statistics.median(samples)

    return False, None
