"""Figura 9.2 — Estados de energía de un ESP32 y cómo se pasa de uno a otro.

Esquema cualitativo (sin corrientes: las de deep sleep están en variantes.json y las demás se miden en placa).
Para cada estado se dice qué sigue alimentado y qué se conserva; las flechas de vuelta llevan las fuentes de despertar.
Salida: png/09-estados-energia.png.
"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch

plt.rcParams.update({"font.size": 7.5, "font.family": "DejaVu Sans"})
W, H = 4.7, 3.6
fig = plt.figure(figsize=(W, H))
ax = fig.add_axes([0, 0, 1, 1])
ax.set_xlim(0, W)
ax.set_ylim(0, H)
ax.axis("off")


def estado(x, y, w, titulo, texto, gris):
    ax.add_patch(FancyBboxPatch((x, y), w, 0.72, boxstyle="round,pad=0.02,rounding_size=0.08",
                                facecolor=gris, edgecolor="black", lw=0.8))
    ax.text(x + w / 2, y + 0.55, titulo, ha="center", va="center", fontweight="bold", fontsize=7.5)
    ax.text(x + w / 2, y + 0.24, texto, ha="center", va="center", fontsize=7, linespacing=1.15)


def flecha(x0, y0, x1, y1):
    ax.add_patch(FancyArrowPatch((x0, y0), (x1, y1), arrowstyle="-|>", mutation_scale=8, lw=0.7, color="black",
                                 shrinkA=0, shrinkB=0))


def rotulo(x, y, texto, ha="center"):
    ax.text(x, y, texto, ha=ha, va="center", fontsize=7, linespacing=1.15)


AN = 1.45
estado(0.6, 2.75, 1.9, "Activo", "CPU, RAM y radio\nencendidas si se usan", "white")
estado(3.05, 2.75, 1.5, "Arranque", "cargador de arranque\ny setup() otra vez", "white")
estado(0.1, 0.75, AN, "Modem sleep", "CPU activa; la radio\nduerme entre balizas", "0.92")
estado(1.62, 0.75, AN, "Light sleep", "CPU parada; RAM y\nregistros se conservan", "0.8")
estado(3.14, 0.75, AN, "Deep sleep", "solo dominio RTC/LP:\nreloj, SRAM RTC, ULP", "0.6")
# bajadas (izquierda de cada par) y subidas (derecha)
flecha(0.65, 2.75, 0.65, 1.47)
flecha(1.0, 1.47, 1.0, 2.75)
rotulo(0.83, 2.1, "WiFi\nsin\ntráfico")
flecha(2.15, 2.75, 2.15, 1.47)
flecha(2.5, 1.47, 2.5, 2.75)
rotulo(2.15, 2.3, "esp_light_\nsleep_start()", ha="right")
rotulo(2.55, 1.72, "tempor.,\nGPIO,\nUART…", ha="left")
flecha(2.45, 2.8, 3.55, 1.47)
rotulo(3.0, 2.5, "esp_deep_\nsleep_start()", ha="left")
flecha(4.25, 1.47, 4.25, 2.75)
rotulo(4.2, 1.85, "RTC, EXT,\nGPIO, ULP,\nLP core", ha="right")
flecha(3.05, 3.11, 2.5, 3.11)
rotulo(0.1, 0.4, "Light sleep: al despertar sigue en la instrucción siguiente.", ha="left")
rotulo(0.1, 0.18, "Deep sleep: al despertar el programa empieza de nuevo (como un RESET).", ha="left")
fig.savefig(Path(__file__).parent / "png" / "09-estados-energia.png", dpi=300)
print(Path(__file__).parent / "png" / "09-estados-energia.png")
