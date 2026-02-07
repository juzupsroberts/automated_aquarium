import time  # laika mērīšanai (intervāli, cooldowni)
from datetime import datetime  # (šobrīd netiek tieši lietots, bet der logiem)
from feed_db import insert_feed, print_last_feed  # DB funkcijas barošanas žurnālam

from config import FEED_TIME_PER_FISH  # konstante: cik ilgi barot vienu zivi
from actuators.servo import dispense_food  # servo vadība barības izsniegšanai
from sensors.ultrasonic import food_available  # ultraskaņas sensors barības līmenim


class FeedingController:
    def __init__(self, fish_count, interval):
        self.fish_count = fish_count  # zivju skaits (ietekmē barošanas ilgumu)
        self.interval = interval  # minimālais laiks starp barošanām

        self.last_feed_time = time.time()  # pēdējās barošanas laiks (timestamp)
        self.feed_counter = 0  # cik reizes jau ir barots

        self.enabled = True  # vai barošanas sistēma ir aktīva

        self.last_distance = None  # pēdējais izmērītais barības attālums (cm)
        self.last_has_food = None  # vai pēdējā pārbaudē bija barība

        # retry loģika (ja nav barības)
        self.retry_delay = 10  # cik sekundes gaidīt līdz nākamajam mēģinājumam
        self.last_error_time = None  # laiks, kad pēdējo reizi konstatēta kļūda

        self.log_lines = []  # iekšējais barošanas notikumu logs
        self._log("[FEED] Barosanas sistema aktivizeta")

        self.feeding_in_progress = False  # aizsardzība pret dubultu barošanu
        self.feeding_happened = False  #

#    def _log(self, msg: str):
#        print(msg)  # izdrukā ziņu konsolē
#       self.log_lines.append(msg)  # saglabā ziņu iekšējā logā
#        if len(self.log_lines) > 200:  # ierobežo loga izmēru
#            self.log_lines = self.log_lines[-200:]

    def disable(self):
        self.enabled = False  # pilnībā atslēdz barošanu
        #self._log("[FEED] Barošana izslēgta")

    def apply_config(self, fish_count, interval):
        self.fish_count = fish_count    # atjauno zivju skaitu no konfigurācijas
        self.interval = interval        # atjauno barošanas intervālu
        self.feed_counter = 0           # atjauno barošanas skaitītāju
        self.last_feed_time = 0         # ļauj barot uzreiz
        self.last_error_time = None     # notīra kļūdu stāvokli
        self.enabled = True             # aktivizē barošanu

    def step(self):
        # galvenā barošanas loģika. to izsauc periodiski no SystemManager

        if not self.enabled:  # ja barošana atslēgta
            return

        now = time.time()  # pašreizējais laiks

        # ===== retry cooldown pēc kļūdas / vai barības beigšanās =====
        if self.last_error_time is not None:
            if now - self.last_error_time < self.retry_delay:
                return  # vēl gaida cooldown periodu
            else:
                self.last_error_time = None  # cooldown beidzies – mēģina atkal

        # ===== normāls barošanas intervāls =====
        if now - self.last_feed_time < self.interval:
            return  # vēl nav pienācis barošanas laiks

        if self.feeding_in_progress:  # ja barošana jau notiek
            return  # novērš papildus izsaukumu

        # ===== barības pieejamības pārbaude =====
        has_food, distance = food_available()  # nolasa ultraskaņas sensoru
        self.last_has_food = has_food          # saglaba true vai false vertibu
        self.last_distance = distance          # saglabā barības līmeni

        if not has_food: # ja nav barība, tad
            self._log(
                f"[FEED] ERROR: Barība nav pieejama – atkārtos pēc {self.retry_delay}s"
            )
            self.last_error_time = now  # fiksē kļūdas laiku
            return

        # ===== BAROŠANA =====
        self.feeding_in_progress = True  # bloķē atkārtotu barošanu
        self.feeding_happened = False    # notīra barošanas notikumu/signalu - šo izmanto system manager
        self.last_feed_time = now        # atjauno pēdējās barošanas laiku atskaitei DB
        self.feed_counter += 1           # palielina barošanas skaitītāju

        duration = self.fish_count * FEED_TIME_PER_FISH
        # barošanas ilgums atkarīgs no zivju skaita

        dispense_food(duration)  # servo izdala barību noteiktu laiku

        # saglabā barošanas notikumu datubāzē
        insert_feed(
            feed_no=self.feed_counter,
            fish_count=self.fish_count,
            duration_s=duration,
            feed_level_cm=distance
        )

        self.feeding_in_progress = False  # barošana pabeigta
        self.feeding_happened = True       # signāls uz SystemManager un UI
