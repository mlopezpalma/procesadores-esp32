"""Figura 26.3 — Diagrama de bloques del lazo de velocidad con PID discreto.

La derivada se calcula sobre la medida y se filtra; la integral se congela cuando la salida
satura hacia fuera (anti-windup). Salida: png/26-bloques-pid.png.
"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

plt.rcParams.update({"font.size": 7.5, "font.family": "DejaVu Sans"})
fig, ax = plt.subplots(figsize=(4.7, 2.6))
ax.set_xlim(0, 10)
ax.set_ylim(0.4, 5.7)
ax.axis("off")


def caja(x, y, w, h, texto, gris="white"):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.02", fc=gris, ec="black", lw=0.8))
    ax.text(x + w / 2, y + h / 2, texto, ha="center", va="center", fontsize=7)


def flecha(x0, y0, x1, y1, texto=None, dy=0.15):
    ax.annotate("", xy=(x1, y1), xytext=(x0, y0), arrowprops=dict(arrowstyle="->", lw=0.8))
    if texto:
        ax.text((x0 + x1) / 2, (y0 + y1) / 2 + dy, texto, ha="center", fontsize=7)


def suma(x, y):
    ax.add_patch(plt.Circle((x, y), 0.2, fc="white", ec="black", lw=0.8))
    ax.text(x, y, "Σ", ha="center", va="center", fontsize=7)


Y = 4.0      # línea principal
YR = 1.2     # línea de realimentación
suma(1.1, Y)
flecha(0.2, Y, 0.9, Y, "r")
ax.text(0.75, Y - 0.45, "−", fontsize=9)
caja(2.2, 4.9, 1.6, 0.6, "kp·e")
caja(2.2, 3.7, 1.6, 0.6, "ki·dt·Σe")
caja(2.2, 2.2, 1.6, 0.8, "−kd·Δy/dt\n(filtro tf)")
flecha(1.3, Y, 2.2, 5.2, "e", dy=0.1)
flecha(1.3, Y, 2.2, Y)
suma(4.6, Y)
flecha(3.8, 5.2, 4.45, Y + 0.15)
flecha(3.8, Y, 4.4, Y)
flecha(3.8, 2.6, 4.45, Y - 0.15)
caja(5.35, 3.65, 1.25, 0.7, "saturación\n±12 V", "0.92")
flecha(4.8, Y, 5.35, Y, "u", dy=0.15)
caja(7.0, 3.6, 1.6, 0.8, "puente H\n+ motor", "0.85")
flecha(6.6, Y, 7.0, Y)
flecha(8.6, Y, 9.8, Y, "ω")
ax.plot([9.3, 9.3], [Y, YR], color="black", lw=0.8)
caja(6.7, 0.8, 2.1, 0.8, "encoder (PCNT)\nΔcuentas/T", "0.92")
flecha(9.3, YR, 8.8, YR)
ax.plot([6.7, 1.1], [YR, YR], color="black", lw=0.8)
flecha(1.1, YR, 1.1, Y - 0.2)
flecha(3.0, YR, 3.0, 2.2)
ax.text(5.0, YR - 0.3, "y: velocidad medida", ha="center", fontsize=7)
ax.plot([5.95, 5.95, 3.5], [3.65, 3.35, 3.35], color="black", lw=0.7, ls="--")
flecha(3.5, 3.35, 3.5, 3.7)
ax.text(6.0, 2.75, "anti-windup: si la salida\nsatura, no integra", ha="left", fontsize=7)
salida = Path(__file__).parent / "png" / "26-bloques-pid.png"
fig.savefig(salida, dpi=300, bbox_inches="tight")
print(salida)
