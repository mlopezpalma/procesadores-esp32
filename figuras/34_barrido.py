"""Figura 34-barrido: matriz pasiva (PMOLED) de 64 filas.

El controlador enciende una fila cada vez durante D·K/Fosc = 54/370 kHz
≈ 146 µs (SSD1306 Rev 1.1, §8.3, valores típicos); una imagen completa
dura 64 filas, unos 9,3 ms (≈ 107 Hz). Cada píxel solo luce 1/64 del
tiempo: para el mismo brillo medio, su luminancia y su corriente de
pico son 64 veces la media. Salida: png/34-barrido.png.
"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter
COMA = FuncFormatter(lambda v, _: f"{v:g}".replace(".", ","))

plt.rcParams.update({"font.size": 7.5, "font.family": "DejaVu Sans"})
TF = 54 / 370e3 * 1e3                    # ms por fila
FR = 64 * TF                             # ms por imagen
fig, ejes = plt.subplots(4, 1, figsize=(4.7, 2.6), sharex=True)
for ax, fila in zip(ejes[:3], (0, 1, 63)):
    for c in range(2):
        a = c * FR + fila * TF
        ax.broken_barh([(a, TF)], (0, 1), color="0.3")
    ax.set_yticks([])
    ax.set_ylabel(f"fila {fila}", rotation=0, ha="right", va="center")
    ax.set_ylim(0, 1.2)
ejes[2].text(FR / 2, 1.25, "...", ha="center", fontsize=8)
ax = ejes[3]
t = [0, 0, TF, TF, FR, FR, FR + TF, FR + TF, 2 * FR]
v = [0, 64, 64, 0, 0, 64, 64, 0, 0]
ax.plot(t, v, color="black", lw=0.9, drawstyle="steps-post")
ax.axhline(1, color="0.45", lw=0.8, ls="--")
ax.text(2 * FR, 4, "media = 1", ha="right", va="bottom", fontsize=7)
ax.set_ylabel("luz de un\npíxel de la fila 0\n(× media)", fontsize=7)
ax.set_ylim(0, 72)
ax.set_xlabel("tiempo (ms); una imagen ≈ 9,3 ms")
for a in ejes:
    for lado in ("right", "top"):
        a.spines[lado].set_visible(False)
for _a in fig.axes:
    _a.xaxis.set_major_formatter(COMA)
fig.tight_layout()
fig.savefig(Path(__file__).parent / "png/34-barrido.png", dpi=300)
