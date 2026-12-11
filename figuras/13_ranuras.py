"""Figura 13-ranuras: las cuatro ranuras de 1-Wire (AN126).

Escribir 1: bajo 6 µs (A). Escribir 0: bajo 60 µs (C). Leer: el
maestro baja 6 µs y suelta; si el esclavo envía 0, mantiene la línea
a 0 (aquí, hasta los 30 µs). El maestro mira a los 15 µs (A + E).
Todas duran 70 µs; entre ranuras la línea vuelve a 1.
"""
from tiempos import dibujar
from decodificadores import Traza
from decodificadores.onewire import senal_onewire

FS = 4e6
ops = {"E1": ("wbit", 1), "E0": ("wbit", 0), "L1": ("rbit", 1),
       "L0": ("rbit", 0)}
trazas = {k: senal_onewire([op], fs=FS) for k, op in ops.items()}
n = min(t.n for t in trazas.values())
# se recorta desde 5 µs antes de la ranura: el eje empieza en -5 µs
i0 = int(15e-6 * FS)
traza = Traza(FS, {k: t.canales["DQ"][i0:n] for k, t in trazas.items()})
t0 = 5e-6
dibujar(traza, list(ops), "png/13-ranuras.png", t0=0.0,
        t1=t0 + 70e-6,
        nombres={"E1": "escribir 1", "E0": "escribir 0",
                 "L1": "leer un 1", "L0": "leer un 0"},
        fases=[(t0, t0 + 6e-6, "A = 6", "E1"),
               (t0, t0 + 60e-6, "C = 60 µs", "E0"),
               (t0, t0 + 6e-6, "A", "L1"),
               (t0 + 6e-6, t0 + 30e-6, "esclavo a 0", "L0")],
        marcas=[(t0 + 15e-6, "mira (+15 µs)"), (t0 + 71e-6, "fin (+70 µs)")])
