"""Decodificadores de buses del libro «Procesadores digitales con
ESP32».

Uso típico:

    from decodificadores import senal_uart, DecodificadorUART
    traza = senal_uart(b"Hola", 115200, fs=4e6)
    for evento in DecodificadorUART(115200).decodificar(traza):
        print(evento)

Cada bus tiene un generador de señal en `senal` (para probar sin
placa) y un decodificador que hereda de `base.Decodificador`.
Los capítulos 13-19 añaden más buses con la misma interfaz.
"""
from .base import Decodificador, Evento, Traza, errores, valores
from .can import DecodificadorCAN, TramaCAN, senal_can, tramas_de
from .dshot import DecodificadorDShot, senal_dshot
from .i2c import DecodificadorI2C
from .i2s import DecodificadorI2S, muestras_de, senal_i2s
from .modbus_rtu import (DecodificadorModbusRTU, analizar_adu, anadir_crc,
                         crc16_modbus, senal_modbus_rtu, tiempos_rtu)
from .nec import DecodificadorNEC, senal_nec
from .onewire import DecodificadorOneWire, crc8, senal_onewire
from .senal import (Cronograma, TransaccionI2C, anadir_pulso,
                    guardar_csv, leer_csv, senal_i2c, senal_spi,
                    senal_uart)
from .spi import DecodificadorSPI, miso_de
from .tm1637 import DecodificadorTM1637, senal_tm1637
from .uart import DecodificadorUART
from .usb_fs import DecodificadorUSBFS, senal_usb_fs
from .ws2812 import DecodificadorWS2812, senal_ws2812

# nombre del bus -> clase; la línea de órdenes busca aquí
DECODIFICADORES = {
    "uart": DecodificadorUART,
    "i2c": DecodificadorI2C,
    "spi": DecodificadorSPI,
    "onewire": DecodificadorOneWire,
    "i2s": DecodificadorI2S,
    "can": DecodificadorCAN,
    "dshot": DecodificadorDShot,
    "nec": DecodificadorNEC,
    "ws2812": DecodificadorWS2812,
    "usb": DecodificadorUSBFS,
    "tm1637": DecodificadorTM1637,
    "modbus": DecodificadorModbusRTU,
}

__all__ = [
    "Cronograma", "DECODIFICADORES", "Decodificador",
    "DecodificadorCAN", "DecodificadorDShot", "senal_dshot", "DecodificadorI2S", "DecodificadorOneWire",
    "TramaCAN", "crc8", "muestras_de", "senal_can", "senal_i2s",
    "senal_onewire", "tramas_de",
    "DecodificadorI2C", "DecodificadorSPI", "DecodificadorUART",
    "Evento", "TransaccionI2C", "Traza", "anadir_pulso", "errores",
    "guardar_csv", "leer_csv", "miso_de", "senal_i2c", "senal_spi",
    "senal_uart", "valores",
    "DecodificadorNEC", "DecodificadorUSBFS", "DecodificadorWS2812",
    "senal_nec", "senal_usb_fs", "senal_ws2812",
    "DecodificadorModbusRTU", "analizar_adu", "anadir_crc",
    "crc16_modbus", "senal_modbus_rtu", "tiempos_rtu",
]
