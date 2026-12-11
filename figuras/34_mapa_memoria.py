"""Figura 34-mapa-memoria: la GDDRAM de una OLED SSD1306 de 128 x 64.

8 páginas de 8 filas; cada byte es una columna de 8 píxeles de una
página, con el bit 0 arriba (hoja de datos SSD1306 Rev 1.1, §8.7). Se
resalta el byte del píxel (37, 21): página 2, byte 2 · 128 + 37 = 293,
bit 5. A la derecha, ese byte ampliado. Salida: png/34-mapa-memoria.png.
"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

plt.rcParams.update({"font.size": 7.5, "font.family": "DejaVu Sans"})
fig, (ax, az) = plt.subplots(1, 2, figsize=(4.7, 2.5),
                             gridspec_kw={"width_ratios": [4.2, 1]})
for p in range(8):
    ax.add_patch(plt.Rectangle((0, 8 * p), 128, 8,
                               color="0.82" if p % 2 else "0.93", lw=0))
    ax.text(129.5, 8 * p + 4, f"página {p}", va="center", fontsize=7)
ax.add_patch(plt.Rectangle((37, 16), 1, 8, color="0.25", lw=0))
ax.plot(37.5, 21.5, marker="o", ms=2.5, color="white")
ax.annotate("byte 293\n(columna 37)", (38, 18), (60, 34), fontsize=7,
            arrowprops={"arrowstyle": "->", "lw": 0.6})
ax.set_xlim(0, 150)
ax.set_ylim(64, 0)                       # fila 0 arriba, como la pantalla
ax.set_xticks([0, 32, 64, 96, 127])
ax.set_yticks([0, 16, 32, 48, 63])
ax.set_xlabel("columna (x)")
ax.set_ylabel("fila (y)")
for lado in ("right", "top"):
    ax.spines[lado].set_visible(False)
# el byte ampliado
for k in range(8):
    on = k == 5
    az.add_patch(plt.Rectangle((0, k), 1, 0.9, color="0.25" if on else "0.9"))
    az.text(1.25, k + 0.45, f"bit {k}  fila {16 + k}", va="center",
            fontsize=7)
az.text(0.5, 8.6, "valor 0x20", ha="center", fontsize=7)
az.set_xlim(-0.2, 4.2)
az.set_ylim(9.2, -0.4)
az.axis("off")
fig.tight_layout()
fig.savefig(Path(__file__).parent / "png/34-mapa-memoria.png", dpi=300)
