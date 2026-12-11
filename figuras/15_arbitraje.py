"""Figura 15-arbitraje: dos nodos empiezan a la vez.

El nodo A envía el identificador 0x123 y el B, 0x125. El bus es un AND
cableado (dominante = 0 gana). Hasta el bit 8 del identificador
coinciden; en el siguiente, B envía recesivo (1) y lee dominante (0):
pierde y pasa a escuchar. La trama de A sigue intacta. Bits sin
relleno (en estos primeros bits no hace falta ninguno).
"""
from tiempos import dibujar
from decodificadores import Traza
from decodificadores.can import TramaCAN, arbitraje, bits_sin_relleno
from decodificadores.senal import Cronograma

BR, FS = 500e3, 16 * 500e3
TB = 1 / BR
a = bits_sin_relleno(TramaCAN(0x123, b"\x01"))[:16]
b = bits_sin_relleno(TramaCAN(0x125, b"\x01"))[:16]
_, perdida = arbitraje([TramaCAN(0x123), TramaCAN(0x125)])
b_real = b[:perdida] + [1] * (len(b) - perdida)    # B se retira
bus = [x & y for x, y in zip(a, b_real)]
cr = Cronograma({"A": 1, "B": 1, "BUS": 1})
cr.espera(2 * TB)
for x, y, z in zip(a, b_real, bus):
    cr.pon("A", x)
    cr.pon("B", y)
    cr.pon("BUS", z)
    cr.espera(TB)
traza = cr.traza(FS)
t0 = 2 * TB
fases = [(t0, t0 + TB, "SOF", "BUS"),
         (t0 + TB, t0 + 12 * TB, "identificador (11 bits)", "A"),
         (t0 + perdida * TB, t0 + (perdida + 1) * TB, "pierde", "B")]
dibujar(traza, ["A", "B", "BUS"], "png/15-arbitraje.png", t0=TB,
        t1=t0 + 16 * TB,
        nombres={"A": "TX nodo A (0x123)", "B": "TX nodo B (0x125)",
                 "BUS": "bus (RX)"},
        fases=fases, marcas=[(t0 + perdida * TB + 0.875 * TB,
                              "B lee 0 y se retira")])
