import spidev # spidev bibliotēka darbam ar SPI interfeisu (Raspberry Pi ar ADC čips)
from config import SPI_BUS, SPI_DEVICE, ADC_MAX_VALUE

def read_adc(channel: int) -> int:
    # Funkcija nolasa analogo vērtību no ADC noteiktā channel, šij gadījumā CH0 no config.py

    spi = spidev.SpiDev()           # Izveido SPI ierīces objektu
    spi.open(SPI_BUS, SPI_DEVICE)   # Atver SPI savienojumu ar norādīto bus un device (CE)
    spi.max_speed_hz = 1_000_000    # Iestata SPI pulksteņa frekvenci (1 MHz)

    cmd = [1, (8 + channel) << 4, 0]
    # SPI komanda ADC nolasīšanai:
    # 1            – starta bits
    # (8+channel)  – single-ended režīms + kanāla numurs
    # << 4         – nobīde, kā prasa ADC protokols
    # 0            – tukšs baits, lai saņemtu atbildi

    response = spi.xfer2(cmd)
    # Nosūta 3 baitus pa SPI un vienlaikus saņem 3 baitus atbildē
    # response ir saraksts ar 3 elementiem

    value = ((response[1] & 3) << 8) | response[2]
    # Izvelk 10 bitu ADC rezultātu:
    # response[1] & 3   – paņem 2 zemākos bitus
    # << 8              – pabīda tos uz augšējiem bitiem
    # | response[2]     – pievieno apakšējos 8 bitus
    # Rezultāts: 0–1023 (10 bitu ADC)

    spi.close()
    # Aizver SPI savienojumu

    # Apgriež, lai lielāks skaitlis = gaišāks
    value = ADC_MAX_VALUE - value
    return value
    # Atgriež apstrādāto ADC vērtību
