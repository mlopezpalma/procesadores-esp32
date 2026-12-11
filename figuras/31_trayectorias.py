"""Figura 31.3 — Dos formas de ir de A = (120, −80, 50) mm a B = (120, 80, 50) mm en 1 s.

Izquierda, vista desde arriba: interpolando las articulaciones (gris) la punta describe un arco que se
aparta unos 24 mm de la recta; interpolando la punta en línea recta (negro) no. Derecha: el ángulo de la
base en los dos casos: los dos con perfil quíntico, que arranca y para sin saltos de velocidad.
Salida: png/31-trayectorias.png.
"""
import numpy as np

from _robot_comun import comas, guardar, limpiar, plt
from robot.brazo import directa, inversa, tray_articular, tray_cartesiana

p0, p1 = (0.12, -0.08, 0.05), (0.12, 0.08, 0.05)
qa = tray_articular(inversa(p0), inversa(p1), 1.0, 0.01)
qc = tray_cartesiana(p0, p1, 1.0, 0.01)
fig, (a1, a2) = plt.subplots(1, 2, figsize=(4.7, 2.3))
for q, col, nom in ((qa, "0.55", "articular"), (qc, "black", "cartesiana")):
    pts = np.array([directa(x) for x in q]) * 1e3
    a1.plot(pts[:, 0], pts[:, 1], color=col, lw=1.2, label=nom)
    a2.plot(np.linspace(0, 1, len(q)), np.degrees(q[:, 0]), color=col, lw=1.0, label=nom)
a1.plot([120, 120], [-80, 80], "o", color="black", ms=3)
a1.plot(0, 0, "+", color="black")
a1.set_aspect("equal")
a1.set_xlim(-10, 150)
a1.set_xlabel("x (mm)")
a1.set_ylabel("y (mm)")
a1.legend(fontsize=7, frameon=False, loc="upper left")
a2.set_xlabel("t (s)")
a2.set_ylabel("q1, base (°)")
for ax in (a1, a2):
    limpiar(ax)
comas(a1, a2)
fig.tight_layout()
guardar(fig, "31-trayectorias.png")
