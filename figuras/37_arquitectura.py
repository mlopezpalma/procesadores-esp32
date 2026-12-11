"""Figura 37.1 — Cómo encaja LVGL 9 en el ESP32 (proyecto 37a).

La aplicación crea objetos; lv_timer_handler() redibuja las zonas inválidas en un búfer parcial;
flush_cb lo manda por SPI con DMA y llama a lv_display_flush_ready(); el read_cb del táctil da
punto y estado; el tick (lv_tick_set_cb con millis) da el tiempo.
Salida: png/37-arquitectura.png.
"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, Rectangle

plt.rcParams.update({"font.size": 7.5, "font.family": "DejaVu Sans"})
W, H = 4.7, 2.9
fig = plt.figure(figsize=(W, H))
ax = fig.add_axes([0, 0, 1, 1])
ax.set_xlim(0, W)
ax.set_ylim(0, H)
ax.axis("off")


def caja(x, y, w, h, t, f="white"):
    ax.add_patch(Rectangle((x, y), w, h, facecolor=f, edgecolor="black", lw=0.8))
    ax.text(x + w / 2, y + h / 2, t, ha="center", va="center", fontsize=7, linespacing=1.2)


def flecha(x1, y1, x2, y2, t="", dx=0.0, dy=0.06):
    ax.add_patch(FancyArrowPatch((x1, y1), (x2, y2), arrowstyle="->", mutation_scale=8, lw=0.8))
    if t:
        ax.text((x1 + x2) / 2 + dx, (y1 + y2) / 2 + dy, t, ha="center", fontsize=6.8)


caja(0.1, 2.25, 1.5, 0.5, "Aplicación\n(widgets, eventos)")
caja(1.95, 1.55, 1.25, 1.2, "LVGL 9.6\nlv_timer_handler()\nzonas inválidas\n→ dibujo por\nsoftware", "0.9")
caja(0.1, 1.0, 1.5, 0.5, "tick: lv_tick_set_cb\n(millis)")
caja(3.45, 2.25, 1.15, 0.5, "búfer 1\n(24 líneas)", "0.8")
caja(3.45, 1.55, 1.15, 0.5, "búfer 2\n(24 líneas)", "0.8")
caja(3.45, 0.25, 1.15, 0.55, "ILI9341\n(RAM de vídeo)")
caja(1.95, 0.25, 1.25, 0.55, "flush_cb: swap,\nsetAddrWindow, DMA")
caja(0.1, 0.25, 1.5, 0.55, "XPT2046 → afín\nread_cb (x, y, estado)")
flecha(1.6, 2.5, 1.95, 2.4, "crea / cambia", dy=0.1)
flecha(1.6, 1.25, 1.95, 1.7, "ms")
flecha(3.2, 2.4, 3.45, 2.5)
flecha(3.2, 1.9, 3.45, 1.8)
flecha(4.0, 1.55, 2.9, 0.8, "área lista", dx=0.25)
flecha(3.2, 0.52, 3.45, 0.52, "SPI\n40 MHz", dy=0.1)
flecha(1.6, 0.52, 1.95, 1.55, "punto", dx=-0.1)
flecha(2.25, 0.8, 2.25, 1.55, "flush_ready", dx=0.35, dy=0.0)
fig.savefig(Path(__file__).parent / "png" / "37-arquitectura.png", dpi=300)
print("png/37-arquitectura.png")
