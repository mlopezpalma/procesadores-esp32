"""Figura 29.3 — Persecución pura.

Izquierda: la geometría. El objetivo está a la distancia L en el camino; el arco tangente al rumbo
que pasa por él tiene curvatura κ = 2·yr/L².
Derecha: el robot sale 30 cm al lado de una recta (arriba) y recorre un cuadrado de 1 m (abajo) con
L = 0,25 m; recorta las esquinas en unos centímetros.
Salida: png/29-pure-pursuit.png.
"""
import math

import numpy as np

from _robot_comun import comas, guardar, limpiar, plt
from robot.persecucion import PurePursuit
from robot.simulador import simular

fig = plt.figure(figsize=(4.7, 2.6))
a1 = fig.add_subplot(1, 2, 1)
L, yr = 1.0, 0.45
xr = math.sqrt(L ** 2 - yr ** 2)
R = L ** 2 / (2 * yr)
xc = np.array([-0.3, 1.45])                  # el camino pasa por el objetivo
a1.plot(xc, yr - 0.3 * (xc - xr), color="0.6", lw=3, solid_capstyle="butt")
a1.text(1.05, 0.42, "camino", fontsize=7, color="0.4")
t = np.linspace(-math.pi / 2, -math.pi / 2 + math.asin(xr / R) * 1.0, 50)
a1.plot(R * np.cos(t), R + R * np.sin(t), color="black", lw=1.0)
ang = np.linspace(0, 2 * math.pi, 100)
a1.plot(L * np.cos(ang), L * np.sin(ang), color="0.6", lw=0.6, ls=":")
a1.annotate("", (xr, yr), (0, 0), arrowprops=dict(arrowstyle="-", lw=0.7, ls="--"))
a1.plot(xr, yr, "o", color="black", ms=3)
a1.text(xr + 0.03, yr - 0.08, "objetivo", fontsize=7)
a1.annotate("", (0.35, 0), (0, 0), arrowprops=dict(arrowstyle="-|>", lw=1.2))
a1.plot([xr, xr], [0, yr], color="0.4", lw=0.7)
a1.text(xr + 0.03, yr / 2 - 0.05, "yr", fontsize=8)
a1.text(0.2, 0.32, "L", fontsize=8)
a1.text(0.03, -0.18, "robot", fontsize=7)
a1.plot([0, 0], [0, R], color="0.6", lw=0.6, ls="--")
a1.plot(0, R, "+", color="black")
a1.text(0.04, R - 0.02, "centro del arco, R = 1/κ", fontsize=7)
a1.set_aspect("equal")
a1.set_xlim(-0.35, 1.5)
a1.set_ylim(-0.3, 1.25)
a1.axis("off")

a2 = fig.add_subplot(2, 2, 2)
d = simular(PurePursuit([(0, 0), (3, 0)]), 30, pose0=(0, 0.3, 0), tau_rueda=0.03)
a2.plot([0, 3], [0, 0], color="0.6", lw=2.5, solid_capstyle="butt")
a2.plot(d["x"], d["y"], color="black", lw=1.0)
a2.set_ylim(-0.1, 0.35)
a2.set_ylabel("y (m)")
limpiar(a2)
a3 = fig.add_subplot(2, 2, 4)
pts = [(0, 0), (1, 0), (1, 1), (0, 1), (0, 0)]
d = simular(PurePursuit(pts), 60, pose0=(0, -0.1, 0.3), tau_rueda=0.03)
a3.plot(*zip(*pts), color="0.6", lw=2.5)
a3.plot(d["x"], d["y"], color="black", lw=1.0)
a3.set_aspect("equal")
a3.set_xlabel("x (m)")
a3.set_ylabel("y (m)")
limpiar(a3)
comas(a2, a3)
fig.tight_layout()
guardar(fig, "29-pure-pursuit.png")
