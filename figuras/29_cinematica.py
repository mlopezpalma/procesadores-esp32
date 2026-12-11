"""Figura 29.1 — Cinemática del robot diferencial: ruedas, vía, velocidades y centro instantáneo de giro.

Robot visto desde arriba con v = 0,2 m/s y ω = 1 rad/s: el centro de giro está a R = v/ω = 0,2 m a la
izquierda; cada rueda va a la velocidad que le toca por su distancia a ese centro.
Salida: png/29-cinematica.png.
"""
import numpy as np
from matplotlib.patches import Circle, FancyArrowPatch, Rectangle

from _robot_comun import comas, guardar, num, plt
from robot.diferencial import ROBOT_EJEMPLO as RB, ruedas_desde_cuerpo

b, r = RB.via, RB.radio
v, w = 0.2, 1.0
wi, wd = ruedas_desde_cuerpo(v, w)
R = v / w
fig, ax = plt.subplots(figsize=(4.7, 3.0))
ax.add_patch(Circle((0, 0), 0.11, fill=False, lw=1.0))
for y in (b / 2, -b / 2):                      # ruedas (rectángulos grises)
    ax.add_patch(Rectangle((-r, y - 0.008), 2 * r, 0.016, color="0.3"))
# La rueda izquierda está en +y (a la izquierda del avance +x)
ax.add_patch(FancyArrowPatch((0, b / 2), (wi * r * 0.6, b / 2), arrowstyle="-|>", mutation_scale=8, lw=1.0, color="black"))
ax.add_patch(FancyArrowPatch((0, -b / 2), (wd * r * 0.6, -b / 2), arrowstyle="-|>", mutation_scale=8, lw=1.0, color="black"))
ax.text(wi * r * 0.6 + 0.01, b / 2 + 0.012, f"vi = r·ωi ≈ {num(wi * r, 3)} m/s", fontsize=7)
ax.text(wd * r * 0.6 + 0.01, -b / 2 - 0.03, f"vd = r·ωd ≈ {num(wd * r, 3)} m/s", fontsize=7)
ax.add_patch(FancyArrowPatch((0, 0), (v * 0.6, 0), arrowstyle="-|>", mutation_scale=9, lw=1.4, color="black"))
ax.text(v * 0.6 + 0.01, -0.012, "v", fontsize=8)
ax.plot([0, 0], [-b / 2, b / 2], color="0.5", lw=0.7, ls="--")
ax.annotate("", (-0.03, b / 2), (-0.03, -b / 2), arrowprops=dict(arrowstyle="<->", lw=0.7))
ax.text(-0.05, -0.005, "b", fontsize=8)
# Centro instantáneo de giro: en (0, R) a la izquierda
ax.plot([0, 0], [b / 2, R], color="0.6", lw=0.7, ls=":")
ax.plot(0, R, "o", color="black", ms=3)
ax.text(0.01, R + 0.005, f"centro instantáneo de giro (R = v/ω = {num(R)} m)", fontsize=7)
arco = np.linspace(-np.pi / 2, -np.pi / 2 + 0.9, 40)
ax.plot(R * np.cos(arco), R + R * np.sin(arco), color="0.5", lw=0.8)
ax.text(0.13, 0.05, "ω", fontsize=8)
ax.set_aspect("equal")
ax.set_xlim(-0.12, 0.30)
ax.set_ylim(-0.13, 0.23)
ax.set_xlabel("x (m), sentido de avance")
ax.set_ylabel("y (m)")
ax.spines[["top", "right"]].set_visible(False)
comas(ax)
fig.tight_layout()
guardar(fig, "29-cinematica.png")
