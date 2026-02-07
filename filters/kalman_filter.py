# filters/kalman_filter.py
# filters/kalman_filter.py
class KalmanFilter:
    def __init__(self, process_variance=0.05, measurement_variance=4):
    # ===== PARAMETRI =====
        # process_variance nozīmē cik ļoti sistēmas stāvoklis
        # var mainīties pats no sevis
        self.process_variance = process_variance

        # measurement_variance nozīmē cik trokšņaini ir sensora mērījumi (ldr ir diezgan trokšņains)
        self.measurement_variance = measurement_variance

    # ===== STĀVOKLIS =====
        self.estimate = 0.0        # Pašreizējais labākais novērtējums
        self.error_estimate = 1.0  # novērtējuma nenoteiktība
        self.initialized = False   # Vai filtrs jau ir uztaisīts

    def update(self, measurement):
     # ===== INICIALIZĀCIJA =====
        # Pirmajā izsaukumā filtrs pieņem,
        # ka šis ir pirmais mērījums un tas ir patiesais
        if not self.initialized:
            self.estimate = measurement
            self.initialized = True
            return measurement

    # ===== prediction (prognozēšana) =====
        # Palielina nenoteiktību, jo sistēma var būt mainījusies
        self.error_estimate += self.process_variance

    # ===== KALMANA PASTIPRINĀJUMS =====
        # Nosaka, cik ļoti uzticēties jaunajam mērījumam
        kalman_gain = self.error_estimate / (
            self.error_estimate + self.measurement_variance
        )

    # ===== KOREKCIJA =====
        # Pielāgo novērtējumu, ņemot vērā jauno mērījumu
        self.estimate += kalman_gain * (measurement - self.estimate)

        # ===== KĻŪDAS ATJAUNOŠANA =====
        # Samazina nenoteiktību pēc korekcijas
        self.error_estimate *= (1 - kalman_gain)

        return self.estimate

