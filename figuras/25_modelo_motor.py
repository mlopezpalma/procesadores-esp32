"""Figura 25.1 — Modelo del motor de continua: malla eléctrica (R, L, f.c.e.m. k·ω) y eje (J, b, par k·i).

Dibujo esquemático hecho con matplotlib (sin datos numéricos). Salida: png/25-modelo-motor.png.
"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Circle, FancyArrowPatch, Rectangle

plt.rcParams.update({"font.size": 7.5, "font.family": "DejaVu Sans"})
fig, ax = plt.subplots(figsize=(4.7, 2.3))
ax.set_xlim(0, 10)
ax.set_ylim(0, 5)
ax.axis("off")
k = dict(color="black", lw=1.0)

# Fuente v (izquierda)
ax.add_patch(Circle((1.0, 2.5), 0.45, fill=False, **k))
ax.text(1.0, 2.62, "+", ha="center", va="center")
ax.text(1.0, 2.3, "−", ha="center", va="center")
ax.text(0.35, 2.5, "v", ha="center", va="center", fontsize=9, style="italic")
ax.plot([1.0, 1.0, 2.0], [2.95, 4.0, 4.0], **k)
ax.plot([1.0, 1.0, 5.4], [2.05, 1.0, 1.0], **k)
# Resistencia en zigzag
xs = np.linspace(2.0, 3.2, 9)
ys = 4.0 + 0.18 * np.array([0, 1, -1, 1, -1, 1, -1, 1, 0])
ax.plot(xs, ys, **k)
ax.text(2.6, 4.45, "R", ha="center", style="italic")
ax.plot([3.2, 3.5], [4.0, 4.0], **k)
# Bobina: cuatro arcos
for j in range(4):
    th = np.linspace(np.pi, 0, 30)
    ax.plot(3.5 + 0.2 + 0.4 * j + 0.2 * np.cos(th), 4.0 + 0.25 * np.sin(th), **k)
ax.text(4.3, 4.45, "L", ha="center", style="italic")
ax.plot([5.1, 5.4, 5.4], [4.0, 4.0, 3.0], **k)
# F.c.e.m.
ax.add_patch(Circle((5.4, 2.5), 0.5, fill=False, **k))
ax.text(5.4, 2.5, "e = k·ω", ha="center", va="center", fontsize=7)
ax.plot([5.4, 5.4], [2.0, 1.0], **k)
ax.text(5.95, 2.95, "+", fontsize=8)
ax.text(5.95, 1.9, "−", fontsize=8)
ax.add_patch(FancyArrowPatch((1.6, 3.7), (2.6, 3.7), arrowstyle="-|>", mutation_scale=8, color="black"))
ax.text(2.1, 3.35, "i", style="italic", ha="center")
# Eje y rotor
ax.plot([5.9, 7.0], [2.5, 2.5], color="0.4", lw=3)
ax.add_patch(Rectangle((7.0, 1.6), 0.5, 1.8, facecolor="0.8", edgecolor="black"))
ax.text(7.25, 3.65, "J", ha="center", style="italic")
ax.plot([7.5, 8.6], [2.5, 2.5], color="0.4", lw=3)
# Amortiguador b
ax.plot([8.0, 8.0], [2.5, 1.5], **k)
ax.add_patch(Rectangle((7.75, 1.0), 0.5, 0.5, fill=False, **k))
ax.plot([7.85, 8.15], [1.3, 1.3], **k)
ax.text(8.45, 1.15, "b", style="italic")
ax.add_patch(FancyArrowPatch((8.7, 1.9), (8.7, 3.1), connectionstyle="arc3,rad=-0.6",
                             arrowstyle="-|>", mutation_scale=8, color="black"))
ax.text(9.05, 2.5, "ω", style="italic", va="center")
ax.text(9.1, 3.4, "τc (carga)", fontsize=7, ha="center")
ax.text(6.2, 0.4, "J·dω/dt = k·i − b·ω − τc", fontsize=7.5, ha="center")
ax.text(3.0, 0.4, "L·di/dt = v − R·i − k·ω", fontsize=7.5, ha="center")
ax.text(6.45, 2.75, "τ = k·i", fontsize=7)
fig.tight_layout()
salida = Path(__file__).parent / "png" / "25-modelo-motor.png"
fig.savefig(salida, dpi=300)
print(salida)
