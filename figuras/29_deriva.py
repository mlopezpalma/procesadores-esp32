"""Figura 29.2 — Deriva de la odometría.

Izquierda: cuadrado de 1 m recorrido con órdenes de tiempo. Sin errores el robot vuelve al origen;
con la rueda derecha un 1 % mayor o con la vía real un 2 % mayor, el camino REAL se tuerce mientras la
odometría (que cree en los valores nominales) sigue dibujando el cuadrado perfecto.
Derecha: error lateral al final de una recta por deslizamiento aleatorio (k = 0,002 m^½), Monte Carlo
de 500 recorridos frente a la fórmula σy = (k/b)·√(2/3)·L^{3/2}, y error sistemático del 1 % en el radio.
Salida: png/29-deriva.png.
"""
import numpy as np

from _robot_comun import comas, guardar, limpiar, plt
from robot.diferencial import ROBOT_EJEMPLO as RB
from robot.simulador import Errores, montecarlo_recta, ordenes_cuadrado, sigmas_teoricas, simular

fig, (a1, a2) = plt.subplots(1, 2, figsize=(4.7, 2.5))
orden, total = ordenes_cuadrado(1.0, 0.2, 1.0)
d0 = simular(orden, total)
a1.plot(d0["xo"], d0["yo"], color="black", lw=1.6, label="odometría (los tres)")
for err, est, nom in ((Errores(radio_d=1.01), "--", "real, radio +1 %"),
                      (Errores(via=1.02), ":", "real, vía +2 %")):
    d = simular(orden, total, errores=err)
    a1.plot(d["x"], d["y"], color="0.45", lw=1.0, ls=est, label=nom)
    a1.plot(d["x"][-1], d["y"][-1], "o", color="0.45", ms=3)
a1.plot(0, 0, "s", color="black", ms=3)
a1.set_aspect("equal")
a1.set_xlabel("x (m)")
a1.set_ylabel("y (m)")
a1.legend(fontsize=7, frameon=False, loc="center", bbox_to_anchor=(0.5, 0.5))
limpiar(a1)

L = np.linspace(0.25, 4, 12)
k = 0.002
mc = [np.std(montecarlo_recta(l, 500, k, semilla=11)["ey"]) for l in L]
teo = [sigmas_teoricas(l, k, RB.via)["y"] for l in L]
sis = 0.01 * L ** 2 / (2 * RB.via)
a2.plot(L, np.array(teo) * 100, color="black", lw=1.0, label="σy, fórmula")
a2.plot(L, np.array(mc) * 100, "o", color="black", ms=2.5, mfc="white", label="σy, Monte Carlo")
a2.plot(L, sis * 100, color="0.5", ls="--", lw=1.0, label="radio +1 %")
a2.set_xlabel("distancia recorrida (m)")
a2.set_ylabel("error lateral (cm)")
a2.legend(fontsize=7, frameon=False)
limpiar(a2)
comas(a1, a2)
fig.tight_layout()
guardar(fig, "29-deriva.png")
