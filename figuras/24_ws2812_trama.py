"""Figura 24.2 — Trama del WS2812: bits 0 y 1 y orden de los bytes.

Tiempos de la hoja de datos del WS2812B (Worldsemi): T0H = 0,4 µs, T0L = 0,85 µs, T1H = 0,8 µs, T1L = 0,45 µs
(±150 ns), bit de 1,25 µs; reinicio con la línea baja ≥ 50 µs (≥ 280 µs en versiones recientes).
Salida: png/24-ws2812-trama.png.
"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

plt.rcParams.update({"font.size": 7.5, "font.family": "DejaVu Sans"})
fig, ejes = plt.subplots(2, 1, figsize=(4.7, 2.9), gridspec_kw={"height_ratios": [1.2, 1]})
ax = ejes[0]
x, y = [0], [0]


def bit(x0, alto):
    return [x0, x0, x0 + alto, x0 + alto, x0 + 1.25], [0, 1, 1, 0, 0]


xs, ys = [], []
for k, (b, alto) in enumerate(((0, 0.4), (1, 0.8))):
    x0 = 0.3 + k * 1.75
    bx, by = bit(x0, alto)
    ax.plot([x0 - 0.3] + bx, [0] + by, color="black", lw=1.0, drawstyle="default")
    ax.annotate("", (x0, 1.15), (x0 + alto, 1.15), arrowprops=dict(arrowstyle="<->", lw=0.6))
    ax.text(x0 + alto / 2, 1.22, f"T{b}H = {str(alto).replace('.', ',')} µs", ha="center", fontsize=7)
    ax.annotate("", (x0, -0.2), (x0 + 1.25, -0.2), arrowprops=dict(arrowstyle="<->", lw=0.6))
    ax.text(x0 + 0.625, -0.42, "1,25 µs", ha="center", fontsize=7)
    ax.text(x0 + 0.62, 0.45, f"bit {b}", ha="center", fontsize=7.5, color="0.3")
ax.set_xlim(0, 3.6)
ax.set_ylim(-0.6, 1.5)
ax.set_xlabel("Tiempo (µs)")
ax.set_yticks([])
ax.spines[["top", "right", "left"]].set_visible(False)
ax.xaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: f"{v:g}".replace(".", ",")))
ax.set_title("a) Un bit es un pulso: corto = 0, largo = 1 (±150 ns)", fontsize=7.5, loc="left")
ax = ejes[1]
bloques = [("G7…G0", 8), ("R7…R0", 8), ("B7…B0", 8), ("LED 2", 24), ("…", 12), ("reinicio\n(línea a 0)", 20)]
x0 = 0
for nombre, ancho in bloques:
    gris = "0.85" if "reinicio" in nombre else ("0.95" if nombre in ("LED 2", "…") else "white")
    ax.add_patch(plt.Rectangle((x0, 0), ancho, 1, facecolor=gris, edgecolor="black", lw=0.7))
    ax.text(x0 + ancho / 2, 0.5, nombre, ha="center", va="center", fontsize=7)
    x0 += ancho
ax.annotate("", (0, 1.25), (24, 1.25), arrowprops=dict(arrowstyle="<->", lw=0.6))
ax.text(12, 1.4, "LED 1: 24 bits = 30 µs", ha="center", fontsize=7)
ax.text(x0 - 10, -0.45, "≥ 50 µs (≥ 280 µs en versiones nuevas)", ha="center", fontsize=7)
ax.set_xlim(-1, x0 + 1)
ax.set_ylim(-0.7, 1.7)
ax.axis("off")
ax.set_title("b) Orden de los datos: verde, rojo y azul, bit más significativo primero", fontsize=7.5, loc="left")
fig.tight_layout()
salida = Path(__file__).parent / "png" / "24-ws2812-trama.png"
fig.savefig(salida, dpi=300)
print(salida)
