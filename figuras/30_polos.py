"""Figura 30.2 — Polos del robot de equilibrio.

Izquierda: polos del modelo linealizado sin control, en el plano s. Uno es positivo (≈ 6,95 s⁻¹): una
desviación crece como e^{λt} y se dobla cada ≈ 100 ms; el polo z = 0 es la posición x, que no tiene
preferencia. Derecha: módulo del polo dominante del lazo cerrado con la cascada del libro en función de
la frecuencia del lazo; por debajo de ≈ 55 Hz sale del círculo unidad y el lazo es inestable.
Salida: png/30-polos.png.
"""
import numpy as np

from _robot_comun import comas, guardar, limpiar, plt
from robot.pendulo import Cascada, linealizar, polos_cascada

fig, (a1, a2) = plt.subplots(1, 2, figsize=(4.7, 2.3))
A, _ = linealizar()
lam = np.linalg.eigvals(A)
a1.axvline(0, color="0.6", lw=0.6)
a1.axhline(0, color="0.6", lw=0.6)
a1.axvspan(0, 20, color="0.9")
a1.plot(lam.real, lam.imag, "x", color="black", ms=6)
desplazamientos = {0: (-14, 2.5), 1: (0, -4), 2: (9, 2.5)}
for z in sorted(lam.real):
    if z < -50:
        dx, dy = 10, 2.5
    else:
        dx, dy = desplazamientos[sum(1 for w in lam.real if -50 < w < z)]
    a1.annotate(f"{z:.1f}".replace(".", ",").replace("-", "−").replace("−0,0", "0"), (z, 0),
                (z + dx, dy), fontsize=7, ha="center",
                arrowprops=dict(arrowstyle="-", lw=0.4, color="0.5"))
a1.text(2, -8, "inestable", fontsize=7)
a1.set_xlim(-100, 20)
a1.set_ylim(-10, 10)
a1.set_xlabel("Re s (s⁻¹)")
a1.set_ylabel("Im s (s⁻¹)")
limpiar(a1)
f = np.linspace(40, 500, 120)
rho = [np.abs(polos_cascada(Cascada(80, 10, 0.8, 0.8, dt=1 / x, divisor=1), dt=1 / x)).max() for x in f]
a2.plot(f, rho, color="black", lw=1.0)
a2.axhline(1, color="0.5", ls="--", lw=0.8)
a2.set_xscale("log")
a2.set_xticks([50, 100, 200, 500])
a2.set_xticklabels(["50", "100", "200", "500"])
a2.set_ylim(0.9, 1.4)
a2.set_xlabel("frecuencia del lazo (Hz)")
a2.set_ylabel("|z| del polo dominante")
limpiar(a2)
comas(a1)
a2.yaxis.set_major_formatter(plt.FuncFormatter(lambda x, _: f"{x:g}".replace(".", ",")))
fig.tight_layout()
guardar(fig, "30-polos.png")
