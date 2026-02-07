from pathlib import Path   # Path failu ceļu veidošana, paradzets temp sensoru mapei
import time                # time.sleep tiek izmantots, lai dotu laiku sensoram pielietot jaunu konfigurāciju

class TemperatureSensor:
    def __init__(self, sensor_map: dict):
        # sensor_map  vārdnīca config.py:
        # {
        #   "T1": "28-00000abcdef",
        #   "T2": "28-00000fedcba" Adreses iepriekš atrod caur termināli
        # }
        self.sensor_map = sensor_map
        # Saglabā sensoru nosaukumu
        self.base_path = Path("/sys/bus/w1/devices")
        # Bāzes ceļš, kur Linux 1-Wire draiveris izveido sensoru mapes

    def set_resolution(self, bits: int):
        # Uzstāda temperatūras sensora izšķirtspēju (bitu skaitu)
        # Atļautās DS18B20 vērtības: 9, 10, 11, 12 bitu, Jo lielāka vērtība jo lēnāka nolasīšana

        if bits not in (9, 10, 11, 12):
            return
        # Ja ievadīta neatļauta izšķirtspēja, neko nedara

        for sensor_id in self.sensor_map.values():
            # Iziet cauri visiem sensoru ID
            res_file = self.base_path / sensor_id / "resolution"
            # Ceļš uz failu, kurā var iestatīt izšķirtspēju
            if res_file.exists():
                # Pārbauda, vai šis sensors atbalsta resolution failu
                try:
                    with open(res_file, "w") as f:
                        f.write(str(bits))
                        # Ieraksta bitu skaitu (saņem no temp_ctrl), šobrīd ierakstīts 10 (100 daļa, ~190 ms)
                except Exception:
                    pass
                    # Ja sensors neatbalsta, ignorē kļūdu
        time.sleep(0.3)
        # Neliela pauze, lai sensors paspētu pielietot jauno konfigurāciju

        print(f"[TEMP] Temperatūras bitu rezolūcija {bits}-bit")
        # ziņojums konsolē

    def _read_sensor(self, sensor_id: str):
        # metode viena sensora nolasīšanai, sensor_id
        try:
            with open(self.base_path / sensor_id / "w1_slave", "r") as f:
                lines = f.readlines()
                # Nolasa abas rindas no w1_slave faila
            if not lines[0].strip().endswith("YES"):
                # Pirmā rinda satur CRC pārbaudes rezultātu
                # Ja nav "YES", dati nav derīgi
                return None
            temp_str = lines[1].split("t=")[-1]
            # 2. rindā temperatūra ir formātā "... t=23125"
            # Izvelk skaitlisko daļu aiz "t="
#DATU APSTRĀDE
            return float(temp_str) / 1000.0
            # Pārvērš no miligrādiem uz °C

        except (OSError, KeyboardInterrupt, ValueError):
            # OSError – fails nav pieejams
            # ValueError – nepareizs formāts
            # KeyboardInterrupt - aptur ar ctrl c
            return None
            # Ja fiksē jebkuru problēmu,  atgriež None

    def read_all(self) -> dict:
        # Nolasa visus sensorus vienā izsaukumā
        return {
            name: self._read_sensor(sensor_id)
            # Katram sensoram izsauc _read_sensor
            for name, sensor_id in self.sensor_map.items()
        }
        # Atgriež, kā piemērs:
        # {
        #   "T1": 24.3,
        #   "T2": 24.1,
        #   "T3": None
        # }

    def average_temp(self, values: dict):
        # Aprēķina vidējo temperatūru no vairākiem sensoriem

        # IGNORE > 30 gradi un < 85 gradi
        valid = [
            v for v in values.values()
            if v is not None and v > 10.0 and v <= 35.0 and v != 85.0
        ]
        return sum(valid) / len(valid) if valid else None
        # Ja ir vismaz viena derīga vērtība -> vidējais
        # Ja nav,  atgriež None
