"""Figura 31.1 — Geometría del brazo de 3 grados de libertad en su plano vertical.

ρ es la distancia horizontal de la punta al eje de la base y z su altura. El hombro está a d1 sobre la
mesa; a2 y a3 son el brazo y el antebrazo. La inversa sale del triángulo hombro-codo-punta: el teorema
del coseno da q3 y la resta de dos ángulos (β − γ) da q2. En gris, la otra solución (codo abajo).
Salida: png/31-brazo.png.
"""
import math

import numpy as np
from matplotlib.patches import Arc

from _robot_comun import guardar, plt
from robot.brazo import BRAZO_EJEMPLO as B, inversa

p = (0.150, 0.0, 0.130)
q = inversa(p)
qb = inversa(p, codo_arriba=False, comprobar_limites=False)
fig, ax = plt.subplots(figsize=(4.2, 3.2))
ax.plot([-0.05, 0.25], [0, 0], color="black", lw=1.0)
ax.plot([0, 0], [0, B.d1], color="black", lw=3)
for qq, col, lw in ((qb, "0.65", 1.2), (q, "black", 2.0)):
    codo = (B.a2 * math.cos(qq[1]), B.d1 + B.a2 * math.sin(qq[1]))
    punta = (codo[0] + B.a3 * math.cos(qq[1] + qq[2]), codo[1] + B.a3 * math.sin(qq[1] + qq[2]))
    ax.plot([0, codo[0], punta[0]], [B.d1, codo[1], punta[1]], color=col, lw=lw, marker="o", ms=4)
codo = (B.a2 * math.cos(q[1]), B.d1 + B.a2 * math.sin(q[1]))
ax.plot([0, p[0]], [B.d1, p[2]], color="0.4", lw=0.7, ls="--")
ax.plot([0, 0.2], [B.d1, B.d1], color="0.6", lw=0.6, ls=":")
ax.add_patch(Arc((0, B.d1), 0.06, 0.06, theta1=0, theta2=math.degrees(q[1]), lw=0.8))
ax.text(0.035, B.d1 + 0.03, "q2", fontsize=8)
ax.add_patch(Arc((0, B.d1), 0.11, 0.11, theta1=0, theta2=math.degrees(math.atan2(p[2] - B.d1, p[0])),
                 lw=0.6, ls="--"))
ax.text(0.06, B.d1 + 0.004, "β", fontsize=8)
ext = (codo[0] + 0.05 * math.cos(q[1]), codo[1] + 0.05 * math.sin(q[1]))
ax.plot([codo[0], ext[0]], [codo[1], ext[1]], color="0.6", lw=0.6, ls=":")
ax.add_patch(Arc(codo, 0.06, 0.06, theta1=math.degrees(q[1] + q[2]), theta2=math.degrees(q[1]), lw=0.8))
ax.text(codo[0] + 0.03, codo[1] - 0.005, "q3 < 0", fontsize=7)
ax.text(codo[0] / 2 - 0.035, (B.d1 + codo[1]) / 2, "a2", fontsize=8)
ax.text((codo[0] + p[0]) / 2 + 0.005, (codo[1] + p[2]) / 2 + 0.005, "a3", fontsize=8)
ax.text(-0.035, B.d1 / 2, "d1", fontsize=8)
ax.text(p[0] + 0.008, p[2] - 0.004, "punta (ρ, z)", fontsize=7)
ax.text(0.09, 0.03, "codo abajo", fontsize=7, color="0.5")
ax.set_aspect("equal")
ax.set_xlim(-0.06, 0.25)
ax.set_ylim(-0.01, 0.22)
ax.set_xlabel("ρ (m)")
ax.set_ylabel("z (m)")
ax.spines[["top", "right"]].set_visible(False)
from _robot_comun import comas  # noqa: E402
comas(ax)
fig.tight_layout()
guardar(fig, "31-brazo.png")
