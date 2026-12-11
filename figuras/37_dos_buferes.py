"""Figura 37.2 — Uno frente a dos búferes parciales (datos de cap37.py).

Pantalla de 320 × 240 en 10 franjas de 24 líneas; enviar una franja por SPI a 40 MHz cuesta ≈ 3,07 ms
y dibujarla, 2 ms (SUPUESTO). Con un búfer, la CPU espera al DMA; con dos, dibuja la franja siguiente
mientras el DMA envía la anterior.
Salida: png/37-dos-buferes.png.
"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

plt.rcParams.update({"font.size": 7.5, "font.family": "DejaVu Sans"})
TD, TE, N = 2.0, 320 * 24 * 16 / 40e6 * 1e3, 10
fig, ax = plt.subplots(figsize=(4.7, 1.9))
t = 0.0
for i in range(N):                                   # un búfer: en serie
    ax.broken_barh([(t, TD)], (2.6, 0.5), color="0.35")
    ax.broken_barh([(t + TD, TE)], (2.0, 0.5), color="0.75")
    t += TD + TE
fin1 = t
for i in range(N):                                   # dos búferes: solapados
    d0 = TD * 0 + i * max(TD, TE)
    ax.broken_barh([(d0, TD)], (0.8, 0.5), color="0.35")
    ax.broken_barh([(d0 + TD, TE)], (0.2, 0.5), color="0.75")
fin2 = TD + N * max(TD, TE)
ax.set_yticks([2.85, 2.25, 1.05, 0.45])
ax.set_yticklabels(["dibujar", "DMA", "dibujar", "DMA"])
ax.text(fin1 + 0.5, 2.3, f"{fin1:.1f} ms".replace(".", ","), va="center", fontsize=7)
ax.text(fin2 + 0.5, 0.5, f"{fin2:.1f} ms".replace(".", ","), va="center", fontsize=7)
ax.text(-1, 3.3, "un búfer", fontsize=7)
ax.text(-1, 1.5, "dos búferes", fontsize=7)
ax.set_xlabel("tiempo (ms) para redibujar toda la pantalla")
ax.set_xlim(-1, fin1 + 8)
ax.set_ylim(0, 3.6)
ax.spines[["top", "right", "left"]].set_visible(False)
fig.tight_layout()
fig.savefig(Path(__file__).parent / "png" / "37-dos-buferes.png", dpi=300)
print("png/37-dos-buferes.png")
