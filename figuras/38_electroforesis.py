"""Figura 38.1 — Tinta electroforética de microcápsulas.

Cada cápsula tiene partículas blancas (carga negativa) y negras (carga positiva) en un fluido claro.
La tensión entre el electrodo común (transparente, arriba) y el del píxel (abajo) las separa: se ve
el color de las que suben. Al quitar la tensión se quedan donde están (biestable).
Salida: png/38-electroforesis.png.
"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Circle, Rectangle

plt.rcParams.update({"font.size": 7.5, "font.family": "DejaVu Sans"})
fig, ax = plt.subplots(figsize=(4.7, 2.3))
ax.set_xlim(0, 10)
ax.set_ylim(0, 5)
ax.axis("off")
ax.add_patch(Rectangle((0.5, 3.7), 9, 0.25, facecolor="0.95", edgecolor="black", lw=0.6))
ax.text(5, 4.15, "electrodo común transparente (ITO)  —  el lector mira desde aquí", ha="center", fontsize=7)
for x0, signo, txt in ((2.5, "+", "píxel a +V: atrae\nlas blancas (−);\nsuben las negras"),
                     (7.5, "−", "píxel a −V: atrae\nlas negras (+);\nsuben las blancas")):
    ax.add_patch(Rectangle((x0 - 1.6, 0.9), 3.2, 0.25, facecolor="0.6", edgecolor="black", lw=0.6))
    ax.text(x0, 0.55, f"electrodo del píxel ({signo})", ha="center", fontsize=7)
    ax.add_patch(Circle((x0, 2.4), 1.2, facecolor="white", edgecolor="black", lw=0.8))
    arriba_blancas = signo == "−"
    import random
    rnd = random.Random(1)
    for k in range(22):
        dx = rnd.uniform(-0.8, 0.8)
        if arriba_blancas:
            ax.add_patch(Circle((x0 + dx, 3.15 + rnd.uniform(-0.15, 0.2)), 0.11, facecolor="white", edgecolor="black", lw=0.4))
            ax.add_patch(Circle((x0 + dx * 0.9, 1.65 + rnd.uniform(-0.2, 0.15)), 0.11, color="black"))
        else:
            ax.add_patch(Circle((x0 + dx, 3.15 + rnd.uniform(-0.15, 0.2)), 0.11, color="black"))
            ax.add_patch(Circle((x0 + dx * 0.9, 1.65 + rnd.uniform(-0.2, 0.15)), 0.11, facecolor="white", edgecolor="black", lw=0.4))
    ax.text(x0 + 1.35, 2.3, txt, fontsize=7, va="center")
ax.text(0.2, 2.4, "cápsula\n≈ decenas\nde µm", fontsize=7, va="center")
fig.tight_layout()
fig.savefig(Path(__file__).parent / "png" / "38-electroforesis.png", dpi=300)
print("png/38-electroforesis.png")
