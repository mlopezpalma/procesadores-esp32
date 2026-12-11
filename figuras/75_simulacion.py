"""Figura 74-simulacion: el robot 75a simulado con python/robot/autonomo.py.

Arriba, la pista ovalada (línea gris), el recorrido del robot (negro), la caja que
se pone en la recta de abajo hasta t = 10 s y la persona que cruza la recta de arriba
entre t = 20 s y 27 s. Abajo, el estado de la máquina y la velocidad frente al tiempo.
Hipótesis: las de autonomo.Escenario (cámara a 15 cm, 25 fotogramas/s, retraso de 40 ms).
"""
from _mensajes import guardar  # noqa: F401
import math

import matplotlib.pyplot as plt
import numpy as np

from robot import autonomo as A
from robot import comportamiento as C

esc = A.Escenario(obstaculos=[A.Obstaculo(1.2, 0.0, 0.05, hasta=10.0)],
                  personas=[A.Persona(0.6, 2.2, 0.0, -0.5, t0=20.0, t1=27.0)])
d = A.simular(esc, 32.0)

fig, (ax, bx) = plt.subplots(2, 1, figsize=(4.7, 4.4), gridspec_kw={"height_ratios": [1.5, 1]})
L, R = esc.pista.recta, esc.pista.radio
s = np.linspace(0, 1, 200)
ax.plot(s * L, 0 * s, color="0.7", lw=4)
ax.plot(s * L, 0 * s + 2 * R, color="0.7", lw=4)
a = np.linspace(-math.pi / 2, math.pi / 2, 100)
ax.plot(L + R * np.cos(a), R + R * np.sin(a), color="0.7", lw=4)
ax.plot(-R * np.cos(a), R + R * np.sin(a), color="0.7", lw=4, label="cinta")
ax.plot(d["x"], d["y"], color="black", lw=0.8, label="robot")
ax.add_patch(plt.Circle((1.2, 0.0), 0.05, fc="white", ec="black", hatch="////", lw=0.8))
ax.annotate("caja (hasta 10 s)", (1.2, -0.05), (1.45, -0.42), fontsize=7,
            arrowprops=dict(arrowstyle="-", lw=0.5))
ax.plot([0.6, 0.6], [2.2, 2.2 - 0.5 * 7], color="black", ls=":", lw=0.9)
ax.annotate("persona (20–27 s)", (0.6, 1.6), (-0.45, 1.75), fontsize=7,
            arrowprops=dict(arrowstyle="-", lw=0.5))
for nombre, est, mk in (("para: obstáculo", C.OBSTACULO, "s"), ("para: persona", C.PERSONA, "^")):
    k = np.where(d["estado"] == est)[0][0]
    ax.plot(d["x"][k], d["y"][k], mk, color="black", ms=4, label=nombre)
ax.set_aspect("equal")
ax.set_xlim(-0.75, 2.25)
ax.set_ylim(-0.55, 1.95)
ax.set_xlabel("x (m)", fontsize=7)
ax.set_ylabel("y (m)", fontsize=7)
ax.tick_params(labelsize=7)
ax.legend(fontsize=6.5, frameon=False, loc="center", ncol=2)

estados = [C.ESPERA, C.SIGUE_LINEA, C.OBSTACULO, C.PERSONA]
nivel = {e: i for i, e in enumerate(estados)}
bx.step(d["t"], [nivel.get(int(e), -1) for e in d["estado"]], where="post", color="black", lw=0.9)
bx.set_yticks(range(len(estados)))
bx.set_yticklabels(["espera", "sigue línea", "obstáculo", "persona"], fontsize=7)
bx.set_ylim(-0.5, len(estados) - 0.5)
cx = bx.twinx()
cx.plot(d["t"], d["v"], color="0.55", lw=0.8)
cx.set_ylabel("v (m/s), en gris", fontsize=7)
cx.set_ylim(-0.02, 0.3)
cx.tick_params(labelsize=7)
bx.set_xlabel("tiempo (s)", fontsize=7)
bx.tick_params(labelsize=7)
bx.set_xlim(0, 32)
fig.tight_layout()
guardar(fig, "75-simulacion.png")
