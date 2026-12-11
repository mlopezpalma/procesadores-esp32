"""Figura 78.x — Dónde vive cada cosa del panel 79a: SRAM interna frente a PSRAM.

Bytes del proyecto: el fotograma (800 × 480 × 2 B) en PSRAM; en SRAM interna, el búfer de dibujo de LVGL (40 líneas),
los dos búferes de rebote del DMA (10 líneas cada uno), el montón de LVGL (LV_MEM_SIZE) y la cola de mensajes.
La alternativa «directo con dos fotogramas» se dibuja al lado. Los números salen de calculos/cap79.py.
Salida: png/78-memoria.png.
"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

W, H = 800, 480
fb = W * H * 2
partes_sram = [("Búfer de LVGL\n(40 líneas)", W * 40 * 2), ("Rebote DMA\n(2 × 10 líneas)", 2 * W * 10 * 2),
               ("Montón de LVGL\n(LV_MEM_SIZE)", 96 * 1024), ("Cola MQTT", 32 * 256)]
plt.rcParams.update({"font.size": 7.5, "font.family": "DejaVu Sans"})
fig, ax = plt.subplots(figsize=(4.7, 2.8))
grises = ["0.25", "0.45", "0.65", "0.85"]
izq = 0
for (n, b), g in zip(partes_sram, grises):
    ax.barh(1, b / 1024, left=izq / 1024, color=g, edgecolor="black", lw=0.6)
    izq += b
ax.barh(0, fb / 1024, color="0.6", edgecolor="black", lw=0.6, hatch="//")
ax.barh(-1, 2 * fb / 1024, color="0.85", edgecolor="black", lw=0.6, hatch="..")
ax.set_yticks([1, 0, -1], ["SRAM interna\n(elegido)", "PSRAM\n(elegido)", "PSRAM\n(directo, 2 fot.)"])
ax.set_xlabel("KiB")
ax.text(izq / 1024 + 15, 1, f"{izq / 1024:.0f} KiB en total".replace(".", ","), va="center", fontsize=7)
ax.text(fb / 1024 + 15, 0, f"un fotograma: {fb / 1024:.0f} KiB", va="center", fontsize=7)
ax.text(2 * fb / 1024 + 15, -1, "", va="center")
ax.text(2 * fb / 1024 - 15, -1, f"{2 * fb / 1024:.0f} KiB", va="center", ha="right", fontsize=7,
        bbox=dict(fc="white", ec="none", pad=1))
from matplotlib.patches import Patch
ax.legend([Patch(fc=g, ec="black", lw=0.6) for g in grises], [n.replace("\n", " ") for n, _ in partes_sram],
          fontsize=7, loc="upper center", frameon=False, ncol=2, bbox_to_anchor=(0.45, -0.28))
ax.set_xlim(0, 1700)
ax.spines[["top", "right"]].set_visible(False)
fig.tight_layout()
salida = Path(__file__).parent / "png" / "79-memoria.png"
fig.savefig(salida, dpi=300)
print(salida)
