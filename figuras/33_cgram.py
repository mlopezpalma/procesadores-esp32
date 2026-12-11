"""Figura 33-cgram: la ñ del proyecto 33a en la CGRAM del HD44780.

Cada carácter de 5 x 8 son 8 bytes, uno por fila; de cada byte se usan
los 5 bits bajos, con el bit 4 a la izquierda. Los bytes son los del
arreglo enye[] de proyectos/33a-lcd-1602-i2c/src/main.cpp.
Salida: png/33-cgram.png.
"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

plt.rcParams.update({"font.size": 7.5, "font.family": "DejaVu Sans"})
ENYE = [0x0D, 0x12, 0x00, 0x16, 0x19, 0x11, 0x11, 0x11]
fig, ax = plt.subplots(figsize=(3.4, 2.6))
for fila, b in enumerate(ENYE):
    y = 7 - fila
    for col in range(5):
        bit = (b >> (4 - col)) & 1
        ax.add_patch(plt.Rectangle((col, y), 0.92, 0.92,
                                   color="0.15" if bit else "0.9"))
    ax.text(5.5, y + 0.46, f"{b:05b}".rjust(5, "0") + f"  0x{b:02X}",
            va="center", family="DejaVu Sans Mono", fontsize=7.5)
for col in range(5):
    ax.text(col + 0.46, 8.25, f"bit {4 - col}", ha="center", fontsize=7)
ax.text(-0.3, 3.9, "filas 0 a 7\n(de arriba abajo)", ha="right",
        va="center", fontsize=7)
ax.set_xlim(-3.2, 9.6)
ax.set_ylim(-0.3, 8.8)
ax.set_aspect("equal")
ax.axis("off")
fig.tight_layout()
fig.savefig(Path(__file__).parent / "png/33-cgram.png", dpi=300)
