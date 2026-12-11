"""Figura 31.2 — Espacio de trabajo del brazo.

Izquierda: puntos (ρ, z) que alcanza la punta en el plano del brazo con los límites del ejemplo
(hombro de 0° a 180°, codo de −150° a 0°). El borde exterior es la circunferencia de radio
a2 + a3 = 220 mm alrededor del hombro. Derecha: vista desde arriba a la altura de la mesa + 60 mm;
la base gira ±90°, así que solo se alcanza la mitad delantera.
Salida: png/31-espacio.png.
"""
import math

import numpy as np

from _robot_comun import comas, guardar, limpiar, plt
from robot.brazo import BRAZO_EJEMPLO as B, Inalcanzable, espacio_de_trabajo, inversa

fig, (a1, a2) = plt.subplots(1, 2, figsize=(4.7, 2.5))
rho, z = espacio_de_trabajo(B, 241)
a1.plot(rho * 1e3, z * 1e3, ",", color="0.55", alpha=0.6)
t = np.linspace(-math.pi / 2, math.pi / 2, 200)
a1.plot((B.a2 + B.a3) * np.cos(t) * 1e3, (B.d1 + (B.a2 + B.a3) * np.sin(t)) * 1e3, color="black", lw=0.6, ls="--")
a1.plot(0, B.d1 * 1e3, "o", color="black", ms=3)
a1.axhline(0, color="black", lw=0.8)
a1.set_aspect("equal")
a1.set_xlabel("ρ (mm)")
a1.set_ylabel("z (mm)")
limpiar(a1)
xs = np.linspace(-240, 240, 161)
ys = np.linspace(-240, 240, 161)
ok = np.zeros((len(ys), len(xs)))
for i, y in enumerate(ys):
    for j, x in enumerate(xs):
        try:
            inversa((x / 1e3, y / 1e3, 0.060))
            ok[i, j] = 1
        except Inalcanzable:
            pass
a2.contourf(xs, ys, ok, levels=[0.5, 1.5], colors=["0.75"])
a2.plot(0, 0, "+", color="black")
a2.set_aspect("equal")
a2.set_xlabel("x (mm)")
a2.set_ylabel("y (mm)")
limpiar(a2)
comas(a1, a2)
fig.tight_layout()
guardar(fig, "31-espacio.png")
