"""Figura 11-arbitraje: dos maestros empiezan a la vez.

El maestro 1 envía la dirección 0x50 (1010000) y el maestro 2, la
0x54 (1010100). En el quinto bit el 2 deja SDA a 1 (suelta la
línea) pero lee 0, porque el 1 la tira a 0: pierde y se retira.
El bus es el AND cableado de las dos salidas de drenador abierto.
"""
from tiempos import dibujar, senal
from decodificadores.base import Traza

F = 100e3
T = 1 / F
FS = 4e6
m1 = senal.senal_i2c([senal.TransaccionI2C(0x50, b"\x01")], F, FS)
m2 = senal.senal_i2c([senal.TransaccionI2C(0x54, b"\x01")], F, FS)
scl = m1.canales["SCL"]
s1 = m1.canales["SDA"]
s2 = m2.canales["SDA"][:len(s1)]
s2 = s2 + [1] * (len(s1) - len(s2))
perdida = None
for i in range(1, len(scl)):
    if scl[i - 1] == 0 and scl[i] == 1 and s2[i] == 1 and s1[i] == 0:
        perdida = i
        break
# desde el bit perdido, el maestro 2 suelta SDA (nivel 1)
s2 = s2[:perdida] + [1] * (len(s2) - perdida)
bus = [a & b for a, b in zip(s1, s2)]
traza = Traza(FS, {"SCL": scl, "M1": s1, "M2": s2, "SDA": bus})
tp = perdida / FS
dibujar(traza, ["SCL", "M1", "M2", "SDA"], "png/11-arbitraje.png",
        t1=tp + 4.5 * T,
        nombres={"M1": "SDA de M1", "M2": "SDA de M2",
                 "SDA": "SDA (bus)"},
        marcas=[(tp, "M2 pierde")],
        fases=[(tp - 4.5 * T, tp + 0.5 * T, "1 0 1 0 | 0  (0x50)",
                "M1"),
               (tp - 4.5 * T, tp + 0.5 * T, "1 0 1 0 | 1  (0x54)",
                "M2")])
