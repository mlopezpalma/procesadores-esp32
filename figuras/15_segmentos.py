"""Figura 15-segmentos: un bit CAN dividido en cuantos de tiempo.

16 TQ a 500 kbit/s (TQ = 125 ns): SYNC (1 TQ), TSEG1 = PROP + FASE1
(13 TQ) y TSEG2 = FASE2 (2 TQ). El punto de muestreo está al final de
TSEG1: (1 + 13)/16 = 87,5 %. SJW = 2 TQ: lo que puede alargarse TSEG1
o acortarse TSEG2 al resincronizar con un flanco.
"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

plt.rcParams.update({"font.size": 7.5, "font.family": "DejaVu Sans"})
SEG = [("SYNC", 1, "0.35"), ("PROP + FASE1 = TSEG1", 13, "0.8"),
       ("FASE2", 2, "0.6")]
fig, ax = plt.subplots(figsize=(4.7, 1.9))
x = 0
for nombre, n, gris in SEG:
    ax.add_patch(plt.Rectangle((x, 0), n, 1, facecolor=gris,
                               edgecolor="black", lw=0.6))
    ax.text(x + n / 2, 1.15, nombre, ha="center", fontsize=7)
    x += n
for k in range(17):
    ax.plot([k, k], [0, -0.12], color="black", lw=0.5)
    if k % 2 == 0:
        ax.text(k, -0.35, str(k), ha="center", fontsize=7)
ax.annotate("punto de muestreo\n14/16 = 87,5 %", xy=(14, 0.5),
            xytext=(9.5, -1.15), fontsize=7,
            arrowprops={"arrowstyle": "->", "lw": 0.6})
ax.plot([14, 14], [-0.1, 1.1], color="black", lw=1.4)
ax.text(8, -1.75, "1 bit = 16 TQ = 2 µs (500 kbit/s; TQ = 125 ns)",
        ha="center", fontsize=7)
ax.set_xlim(-0.5, 16.5)
ax.set_ylim(-2.0, 1.5)
ax.axis("off")
fig.tight_layout()
fig.savefig(Path(__file__).parent / "png" / "15-segmentos.png", dpi=300)
