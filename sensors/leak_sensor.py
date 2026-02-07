import time
from config import LEAK_THRESHOLD, LEAK_HOLD_TIME, LEAK_RESET_TIME, ADC_LEAK_CH
from sensors.adc import read_adc_raw

class LeakSensor:
    def __init__(self):
        self._wet_start = None
        self._dry_start = None
        self._active = False

    def update(self) -> bool:
        value = read_adc_raw(ADC_LEAK_CH)  # NAV invertēts
        now = time.time()

        # ===== MITRS =====
        if value >= LEAK_THRESHOLD:
            self._dry_start = None
            if self._wet_start is None:
                self._wet_start = now
            if now - self._wet_start >= LEAK_HOLD_TIME: # leak hold ir cik ilgi jabut mitram lai pieņemtu, ka ir avarija
                self._active = True        # sistēma iesledz 'leak active' stāvokli

        # ===== SAUSS ===== Šī  daļa tiek izpildīta tad, ja leak sensors rāda 'sauss'
        else:
            # Ja vairs nav mitrs, tad iepriekšējais 'wet' periods ir beidzies
            self._wet_start = None # nodzēš mitruma sākuma laiku
            if self._active:
                # Šī loģika darbojas TIKAI tad, ja noplūde jau bija aktīva/ avarijas stavoklis
                if self._dry_start is None:
                    # Ja sausuma taimeris vēl nav palaists,
                    # tas nozīmē, ka 'sausais stāvoklis sākās TIKKO TAGAD
                    self._dry_start = now
                    # Saglabā laiku, kad sensors kļuva sauss (sāk skaitīt sausuma ilgumu)
                if now - self._dry_start >= LEAK_RESET_TIME:
                    # Ja sensors ir bijis nepārtraukti sauss  vismaz LEAK_RESET_TIME sekundes
                    self._active = False # Noņem 'noplūdes' stāvokli, Sistēma iziet no avārijas režīma
                    self._dry_start = None # nodzēš sausuma taimeri

            return self._active
            # Atgriež aktuālo noplūdes stāvokli:
            # True  leak joprojām aktīvs
            # False vide ir sausa, noplūdes nav

