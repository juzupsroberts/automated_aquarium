from rpi_ws281x import PixelStrip, Color
from config import *
import threading
import statistics
from collections import deque
import time


# ===== LED STRIPES INICIALIZĀCIJA =====
# PixelStrip – zema līmeņa WS2812 (NeoPixel) draiveris
strip = PixelStrip(
    LED_COUNT,        # LED skaits
    LED_PIN,          # GPIO pins
    LED_FREQ_HZ,      # frekvence
    LED_DMA,          # DMA kanāls
    LED_INVERT,       # inversija
    LED_BRIGHTNESS,   # spilgtums
    LED_CHANNEL       # PWM kanāls
)

# ===== GLOBĀLIE STĀVOKĻI =====
_current_color = COLOR_NIGHT        # Pašreiz uzliktā krāsa
_current_state = "NIGHT"            # Pašreizējais dienas režīms
_last_target = None                 # Pēdējā mērķa krāsa (optimizācijai)
_last_applied_state = None          # Pēdējais uzliktais state
_last_requested_state = None        # Pēdējais pieprasītais state

fade_thread = None                  # Fade animācijas pavediens
cancel_fade = None                  # Event fade pārtraukšanai

# ===== BOOTSTRAP PARAMETRI =====
BOOT_N = 5                           # Cik sākuma mērījumus savāc
_boot_samples = deque(maxlen=BOOT_N) # tikai krājas 5, vecāko nomet nost
_boot_done = False                   # Vai bootstrap pabeigts

# ===== INICIALIZĀCIJA =====
def init_lighting():
    global _last_applied_state

    # palaiž LED stripus
    strip.begin()

    # Uzreiz uzliek nakts režīmu
    lights_off()
    _last_applied_state = "NIGHT"

def lights_off():
    # Faktiski – iestata NIGHT krāsu
    set_all(COLOR_NIGHT)

# ===== SĀKUMA STĀVOKĻA NOTEIKŠANA =====
def start_state(v):
    # Nosaka sākotnējo dienas režīmu pēc gaismas līmeņa
    if v >= DAY_START_TRESH:
        return "DAY"
    if v >= MORNING_TRESH:
        return "MORNING"
    if v <= NIGHT_TRESH:
        return "NIGHT"
    return "EVENING"


# ===== KRĀSAS PIELIETOŠANA KONKRĒTAM STĀVOKLIM =====
def apply_lighting_for_state(state):
    global fade_thread, cancel_fade, _last_target

    # Kartē stāvokli uz mērķa krāsu
    target = {
        "NIGHT": COLOR_NIGHT,
        "MORNING": COLOR_MORNING,
        "DAY": COLOR_DAY,
        "EVENING": COLOR_EVENING,
    }[state]

    # Ja krāsa nemainās – neko nedara
    if target == _last_target:
        return
    _last_target = target

    # Ja iepriekšējā fade animācija vēl darbojas – pārtrauc
    if cancel_fade is not None:
        cancel_fade.set()

    # Uzsāk jaunu fade animāciju atsevišķā pavedienā
    cancel_fade = threading.Event()
    fade_thread = threading.Thread(
        target=fade_to_color,
        args=(target, cancel_fade),
        daemon=True
    )
    fade_thread.start()

    print("APPLY ", state, " target ", target, " thread_alive",
          fade_thread and fade_thread.is_alive())


# ===== DIENAS STĀVOKĻA ATJAUNOŠANA =====
def update_light_state(light_value):
    global _current_state

    previous_state = _current_state

    # Histerēzes loģika – izvairās no lēkāšanas
    if _current_state == "NIGHT":
        if light_value > MORNING_TRESH:
            _current_state = "MORNING"

    elif _current_state == "MORNING":
        if light_value > DAY_START_TRESH:
            _current_state = "DAY"

    elif _current_state == "DAY":
        if light_value < EVENING_TRESH:
            _current_state = "EVENING"

    elif _current_state == "EVENING":
        if light_value < NIGHT_TRESH:
            _current_state = "NIGHT"
        elif light_value > DAY_START_TRESH:
            _current_state = "DAY"

    # Debug izdruka tikai stāvokļa maiņas brīdī
    if DEBUG and _current_state != previous_state:
        print(
            f"{previous_state} -> {_current_state} "
            f"(light={light_value})"
        )

    return _current_state


# ===== GALVENĀ FUNKCIJA (izsauc no SystemManager) =====
def set_lighting(light_value):
    global _boot_done, _boot_samples, _current_state, _last_requested_state

    # ===== BOOTSTRAP POSMS =====
    # Savāc vairākus mērījumus, lai izvairītos no kļūdaina starta
    if not _boot_done:
        _boot_samples.append(light_value)

        if len(_boot_samples) < BOOT_N:
            return  # vēl krāsu nemaina

        # Izmanto mediānu
        m = statistics.median(_boot_samples)

        _current_state = start_state(m)
        _last_requested_state = _current_state

        apply_lighting_for_state(_current_state)
        _boot_done = True
        return

    # ===== NORMĀLAIS DARBA REŽĪMS =====
    new_state = update_light_state(light_value)

    # Ja state nav mainījies – neko nedara
    if new_state == _last_requested_state:
        return

    apply_lighting_for_state(new_state)
    _last_requested_state = new_state


# ===== GAMMA KOREKCIJA =====
def apply_gamma(value):
    # Korekcija cilvēka uztverei (nelineāra)
    return int(((value / 255.0) ** GAMMA) * 255)

def gamma_color(color_tuple):
    r, g, b = color_tuple
    return Color(
        apply_gamma(r),
        apply_gamma(g),
        apply_gamma(b)
    )


# ===== VIENMĒRĪGA KRĀSAS UZLIKŠANA =====
def set_all(color_tuple):
    corrected = gamma_color(color_tuple)

    for i in range(LED_COUNT):
        strip.setPixelColor(i, corrected)

    strip.show()


# ===== KRĀSU PĀREJAS ANIMĀCIJA =====
def fade_to_color(target_color, cancel_event, steps=250, delay=0.03): # steps cik smalka pareja un delaj starp soļiem
    global _current_color

    r1, g1, b1 = _current_color # sākuma krāsas
    r2, g2, b2 = target_color # krāsas uz kurām pāriet

    next_t = time.monotonic() # ir teikts ka laba prakse izmantot pulksteni, kas neiet atpakaļ. novērš kautkādas potenciālas problēmas


    for i in range(steps + 1):
        if cancel_event.is_set(): # ja tiek aizvērts logs tad uzreiz animāciju pārtrauc
            return
        # interpolācijas koeficientu aprēķina, (interpolācija: starpvērtību atrašana pēc virnkes)
        ratio = i / steps
        # aprēķina pārejas progresu no sākuma līdz beigām
        # ja i=0 tad sākums, ja i=1 tad sasniegts mērķis. Piemēram ratio = 125/250 = 0.5, utt
        r = int(r1 + (r2 - r1) * ratio) # (r2-r1) cik daudz jāmainās, * ratio (cik daudz jau izmainijies, r1+ (pieskaita sākuma vērtībai)
        g = int(g1 + (g2 - g1) * ratio)
        b = int(b1 + (b2 - b1) * ratio)

        set_all((r, g, b))

        # Precīza laika kontrole
        next_t += delay
        sleep_for = next_t - time.monotonic()
        if sleep_for > 0:
            time.sleep(sleep_for)

    # Saglabā jauno krāsu kā aktuālo
    _current_color = target_color


def get_current_state():
    # Atgriež pašreizējo dienas režīmu (UI / debug)
    return _current_state
