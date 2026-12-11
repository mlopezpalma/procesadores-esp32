"""Figura 12-jedec: lectura del identificador JEDEC (orden 0x9F) de
una flash W25Q en modo 0 a 1 MHz, con las fases de la transacción.

La respuesta EF 40 18 es la de una W25Q128 (hoja de datos de Winbond:
fabricante 0xEF, tipo 0x40, capacidad 0x18); otra memoria da otros
bytes.
"""
from tiempos import dibujar, senal

F = 1e6
FS = 32e6
MOSI = bytes([0x9F, 0x00, 0x00, 0x00])
MISO = bytes([0xFF, 0xEF, 0x40, 0x18])
traza = senal.senal_spi(MOSI, MISO, F, FS, modo=0)

h = 0.5 / F
t0 = 2 * h                     # CS baja
byte = 16 * h                  # 8 bits = 8 µs


def fase(k, texto, canal):
    return (t0 + k * byte, t0 + (k + 1) * byte, texto, canal)


dibujar(traza, ["CS", "SCLK", "MOSI", "MISO"], "png/12-jedec.png",
        fases=[fase(0, "orden 0x9F (8 µs)", "MOSI"),
               (t0 + byte, t0 + 4 * byte, "relleno: 3 × 0x00", "MOSI"),
               fase(1, "fabricante 0xEF", "MISO"),
               fase(2, "tipo 0x40", "MISO"),
               fase(3, "capacidad 0x18", "MISO")],
        marcas=[(t0, "CS baja"), (t0 + 4 * byte + h, "CS sube")])
