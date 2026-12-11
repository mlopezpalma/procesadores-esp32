"""Figura 36.6 — Tiempos de una línea de un panel RGB paralelo (Waveshare 4,3": 800 px, HSYNC 4, HBP 8, HFP 8).

PCLK marca cada píxel; HSYNC separa líneas; DE (data enable) está alto solo durante los 800 píxeles útiles.
Los márgenes (porches) son ciclos de PCLK sin datos. El eje no está a escala en la zona activa (corte).
Salida: png/36-rgb-tiempos.png.
"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

plt.rcParams.update({"font.size": 7.5, "font.family": "DejaVu Sans"})
fig, ax = plt.subplots(figsize=(4.7, 2.4))
# segmentos en unidades de PCLK (zona activa comprimida a 40)
HPW, HBP, ACT, HFP = 4, 8, 40, 8
total = HPW + HBP + ACT + HFP
x = np.arange(0, total + 1)
niveles = {
    "HSYNC": [0 if i < HPW else 1 for i in x],
    "DE": [1 if HPW + HBP <= i < HPW + HBP + ACT else 0 for i in x],
}
for k, (n, v) in enumerate(niveles.items()):
    ax.step(x, np.array(v) * 0.8 + 2 * (1 - k) + 1, where="post", color="black", lw=0.9)
    ax.text(-1, 2 * (1 - k) + 1.4, n, ha="right", va="center")
t = np.linspace(0, total, total * 20)
ax.plot(t, 0.4 * (np.sign(np.sin(2 * np.pi * t)) + 1) / 2 + 0.2, color="0.4", lw=0.5)
ax.text(-1, 0.4, "PCLK", ha="right", va="center")
for x0, w, txt in ((0, HPW, "pulso\n4"), (HPW, HBP, "back\nporch 8"), (HPW + HBP, ACT, "800 píxeles útiles (D0–D15)"),
                   (HPW + HBP + ACT, HFP, "front\nporch 8")):
    ax.annotate("", xy=(x0, 5.3), xytext=(x0 + w, 5.3), arrowprops=dict(arrowstyle="<->", lw=0.6))
    ax.text(x0 + w / 2, 5.45, txt, ha="center", va="bottom", fontsize=7)
ax.axvline(HPW + HBP + ACT / 2, color="white", lw=4)
ax.text(HPW + HBP + ACT / 2, 2.1, "//", ha="center", fontsize=8)
ax.set_xlim(-12, total + 1)
ax.set_ylim(0, 6.6)
ax.axis("off")
ax.text(total / 2, -0.1, "una línea = 4 + 8 + 800 + 8 = 820 ciclos de PCLK", ha="center", va="top", fontsize=7)
fig.tight_layout()
salida = Path(__file__).parent / "png" / "36-rgb-tiempos.png"
fig.savefig(salida, dpi=300)
print(salida)
