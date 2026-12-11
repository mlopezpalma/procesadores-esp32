"""Figura 30.1 — El robot de equilibrio como péndulo invertido sobre ruedas.

Coordenadas: x, posición del eje; θ, inclinación del cuerpo desde la vertical; ψ, giro de la rueda
respecto al cuerpo (lo que mide el encoder). Fuerzas: el peso M·g en el centro de masas, a la
distancia l del eje, y el par τ del motor, que actúa a la vez sobre la rueda (+τ) y sobre el cuerpo (−τ).
Salida: png/30-pendulo.png.
"""
import math

import numpy as np
from matplotlib.patches import Arc, Circle, FancyArrowPatch, Polygon

from _robot_comun import guardar, plt

th = math.radians(14)
r, l, h = 0.33, 1.0, 1.6
fig, ax = plt.subplots(figsize=(4.0, 3.3))
ax.plot([-1.2, 1.8], [-r, -r], color="black", lw=1.0)
ax.add_patch(Circle((0, 0), r, fill=False, lw=1.2))
ax.plot(0, 0, "o", color="black", ms=3)
u = np.array([math.sin(th), math.cos(th)])      # eje del cuerpo
n = np.array([math.cos(th), -math.sin(th)])
esq = [0.18 * n, 0.18 * n + h * u, -0.18 * n + h * u, -0.18 * n]
ax.add_patch(Polygon(esq, closed=True, fill=True, fc="0.9", ec="black", lw=1.0))
cm = l * u
ax.plot(*cm, "o", color="black", ms=5)
ax.text(cm[0] + 0.12, cm[1] + 0.02, "centro de masas (M, I_c)".replace("_c", "c"), fontsize=7)
ax.add_patch(FancyArrowPatch(cm, cm + np.array([0, -0.6]), arrowstyle="-|>", mutation_scale=9, color="black"))
ax.text(cm[0] + 0.05, cm[1] - 0.55, "M·g", fontsize=8)
ax.plot([0, 0], [0, 1.9], color="0.5", lw=0.7, ls="--")
ax.add_patch(Arc((0, 0), 1.3, 1.3, theta1=90 - math.degrees(th), theta2=90, lw=0.8))
ax.text(0.06, 0.72, "θ", fontsize=9)
ax.annotate("", cm - 0.3 * n, -0.3 * n, arrowprops=dict(arrowstyle="<->", lw=0.6))
ax.text(-0.42, 0.45, "l", fontsize=9)
ax.add_patch(FancyArrowPatch((0, -r - 0.18), (0.6, -r - 0.18), arrowstyle="-|>", mutation_scale=9, color="black"))
ax.text(0.65, -r - 0.22, "x", fontsize=9)
ax.add_patch(Arc((0, 0), 0.45, 0.45, theta1=200, theta2=330, lw=0.8))
ax.text(-0.42, -0.14, "ψ, τ", fontsize=8)
ax.text(-1.15, 1.75, "IMU", fontsize=7)
imu = 1.45 * u
ax.plot(*imu, "s", color="black", ms=4)
ax.annotate("", imu, (-0.95, 1.75), arrowprops=dict(arrowstyle="-", lw=0.5, color="0.4"))
ax.set_aspect("equal")
ax.set_xlim(-1.2, 1.8)
ax.set_ylim(-0.65, 2.0)
ax.axis("off")
fig.tight_layout()
guardar(fig, "30-pendulo.png")
