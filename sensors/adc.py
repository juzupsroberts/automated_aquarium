import spidev
from config import SPI_BUS, SPI_DEVICE

def read_adc_raw(channel: int) -> int:
    spi = spidev.SpiDev()
    spi.open(SPI_BUS, SPI_DEVICE)
    spi.max_speed_hz = 1_000_000

    cmd = [1, (8 + channel) << 4, 0]
    response = spi.xfer2(cmd)

    value = ((response[1] & 3) << 8) | response[2]

    spi.close()
    return value