"""Figura 13-reinicio: reinicio y pulso de presencia del 1-Wire.

El maestro baja DQ 480 µs (H) y la suelta; la pull-up la sube, el
DS18B20 espera 15-60 µs y responde bajándola 60-240 µs. El maestro
mira la línea a los 70 µs de soltarla (I) y espera 410 µs más (J).
Tiempos de Maxim AN126 y de la hoja de datos del DS18B20.
"""
from tiempos import dibujar
from decodificadores.onewire import H, I, J, senal_onewire

tr = senal_onewire([("reset",)], fs=2e6)
t0 = 20e-6
fin = t0 + H
dibujar(tr, ["DQ"], "png/13-reinicio.png", t1=fin + I + J + 30e-6,
        alto_canal=1.0,
        fases=[(t0, fin, "maestro a 0: H = 480 µs", "DQ"),
               (fin + 30e-6, fin + 150e-6, "presencia", "DQ")],
        marcas=[(fin + I, "mira: I = 70 µs tras soltar"),
                (fin + I + J, "fin (J = 410 µs)")])
