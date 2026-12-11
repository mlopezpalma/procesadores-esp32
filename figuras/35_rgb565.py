"""Figura 35-rgb565: los 16 bits de un píxel RGB565.

Ejemplo: naranja (255, 165, 0) -> 5 bits altos del rojo, 6 del verde y
5 del azul = 0xFD20. Por SPI sale primero el byte alto (0xFD) y luego
el bajo (0x20). Salida: png/35-rgb565.png.
"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

plt.rcParams.update({"font.size": 7.5, "font.family": "DejaVu Sans"})
r, g, b = 255, 165, 0
palabra = ((r & 0xF8) << 8) | ((g & 0xFC) << 3) | (b >> 3)
campos = [("R", 11, 5, "0.25"), ("G", 5, 6, "0.55"), ("B", 0, 5, "0.8")]
fig, ax = plt.subplots(figsize=(4.7, 1.9))
for nombre, desde, n, gris in campos:
    for k in range(n):
        bit = desde + k
        x = 15 - bit
        valor = (palabra >> bit) & 1
        ax.add_patch(plt.Rectangle((x, 0), 0.95, 1, color=gris, lw=0))
        ax.text(x + 0.47, 0.5, str(valor), ha="center", va="center",
                color="white" if gris == "0.25" else "black", fontsize=8)
        ax.text(x + 0.47, 1.15, str(bit), ha="center", fontsize=6.5)
    x0 = 15 - (desde + n - 1)
    ax.text(x0 + n / 2 - 0.03, -0.35, f"{nombre}: {n} bits",
            ha="center", va="top", fontsize=7)
ax.text(8, 1.6, f"naranja ({r}, {g}, {b}) = 0x{palabra:04X}",
        ha="center", fontsize=7.5)
for i, (txt, x) in enumerate((("1.er byte por SPI: 0x%02X" % (palabra >> 8), 4),
                              ("2.º byte: 0x%02X" % (palabra & 0xFF), 12))):
    ax.annotate("", (x - 4 + 0.05, -1.1), (x + 4 - 0.1, -1.1),
                arrowprops={"arrowstyle": "<->", "lw": 0.6})
    ax.text(x, -1.25, txt, ha="center", va="top", fontsize=7)
ax.set_xlim(-0.5, 16.5)
ax.set_ylim(-1.9, 2.0)
ax.axis("off")
fig.tight_layout()
fig.savefig(Path(__file__).parent / "png/35-rgb565.png", dpi=300)
