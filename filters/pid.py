import time


class PID:
    def __init__(self, kp, ki, kd):
        # ===== PID koeficienti =====
        self.kp = kp  # Proporcionālais koeficients - reakcija uz kļūdu ( liels Kp, ātri )
        self.ki = ki  # Integrālais koeficients - cik ilgi kļūda stāv
        self.kd = kd  # Diferenciālais koeficients - cik ātri kļūda izmainās

        # ===== Iekšējie stāvokļi =====
        self.integral = 0.0  # Uzkrātā integrālā kļūda
        self.last_error = None  # Kļūda iepriekšējā ciklā
        self.last_time = None  # Laiks iepriekšējā ciklā
        self.last_output = 0.0  # Pēdējā PID izejas vērtība

        # ===== Izejas ierobežojumi =====
        self.output_min = 0.0
        self.output_max = 90.0  # Nekad nedod 100% jaudu, drošībai

        # ===== Izejas izmaiņas ierobežojums =====
        self.max_step = 15.0  # Maksimālā % izmaiņa vienā ciklā, tā lai nav uzreiz leciens no 5% uz 50%

    def update(self, setpoint, measured):
        # ===== ja nav mērījuma =====
        if measured is None:
            return self.last_output

        # Regulācijas kļūda
        error = setpoint - measured
        now = time.time()

        # ===== Pirmais cikls =====
        if self.last_time is None:
            self.last_time = now
            self.last_error = error
            self.last_output = 0.0
            return 0.0

        # Laika starpība starp diviem PID aprēķiniem
        dt = now - self.last_time
        if dt <= 0:
            return self.last_output

        # ===== INTEGRĀLĀ DAĻA =====
        # Integrē tikai tad, ja izeja nav sasniegusi robežu
        if self.output_min < self.last_output < self.output_max:
            self.integral += error * dt

        # ===== DIFERENCIĀLĀ DAĻA ===== kļūdas izmaiņas ātrums laikā
        derivative = (error - self.last_error) / dt # kļūda aug vai samazinās
        # piemēram (1 - 2) / 1 = -1 (kļūda samazinājās, tad pid samazina jaudu)

        # ===== PID FORMULA =====
        raw_output = (
                self.kp * error +
                self.ki * self.integral +
                self.kd * derivative
        )

        # ===== IZEJAS IEROBEŽOŠANA =====
        raw_output = max(self.output_min, min(raw_output, self.output_max))

        # ===== IZEJAS slīpuma IEROBEŽOŠANA =====
        # Neļauj izejai strauji mainīties
        delta = raw_output - self.last_output
        delta = max(-self.max_step, min(delta, self.max_step))
        output = self.last_output + delta

        # ===== SAGLABĀ STĀVOKĻUS =====
        self.last_error = error
        self.last_time = now
        self.last_output = output

        return output

    def reset(self):
        self.integral = 0.0
        self.last_error = None
        self.last_time = None
        self.last_output = 0.0
