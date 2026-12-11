"""Figura 15-trama: una trama estándar completa en la patilla RX.

Identificador 0x0A5 con dos bytes, CA FE, a 500 kbit/s. Los campos y
los bits de relleno (marcas «r») salen del generador del libro; la
trama la valida el decodificador CAN del libro.
"""
from tiempos import dibujar
from decodificadores.can import (DecodificadorCAN, TramaCAN,
                                 bits_sin_relleno, crc15, rellenar,
                                 senal_can, tramas_de)

BR, FS = 500e3, 16 * 500e3
TB = 1 / BR
t = TramaCAN(0x0A5, b"\xCA\xFE")
tr = senal_can([t], BR, FS)
assert tramas_de(DecodificadorCAN(BR).decodificar(tr)) == [(0x0A5,
                                                            b"\xCA\xFE")]
base = bits_sin_relleno(t)
crc = crc15(base)
_, pos = rellenar(base + [(crc >> k) & 1 for k in range(14, -1, -1)])
# posición (en bits rellenados) del final de cada campo sin relleno
fin_campos = {"SOF": 1, "ID": 12, "ctrl": 19, "datos": 35, "CRC": 50}


def a_rellenado(n):
    """Bit n sin relleno -> posición con los rellenos anteriores."""
    k = n
    for p in pos:
        if p <= k:
            k += 1
    return k


t0 = 11 * TB
fases, ini = [], 0
for nombre, fin in fin_campos.items():
    f = a_rellenado(fin)
    fases.append((t0 + ini * TB, t0 + f * TB, nombre, "RX"))
    ini = f
fases.append((t0 + ini * TB, t0 + (ini + 3) * TB, "ACK", "RX"))
fases.append((t0 + (ini + 3) * TB, t0 + (ini + 10) * TB, "EOF", "RX"))
dibujar(tr, ["RX"], "png/15-trama.png", t0=t0 - 2 * TB,
        t1=t0 + (ini + 12) * TB, alto_canal=0.9, fases=fases,
        marcas=[(t0 + (p + 0.5) * TB, "r") for p in pos])
