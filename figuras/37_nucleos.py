"""Figura 37.4 — Reparto entre núcleos en los proyectos 37c, 37d y 37e.

Núcleo 0: adquisición (sensores, ADC con DMA, robot o MQTT) a ritmo fijo. Núcleo 1: loop() con LVGL.
Solo una cola cruza la frontera; LVGL no se llama nunca desde el núcleo 0.
Salida: png/37-nucleos.png.
"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, Rectangle

plt.rcParams.update({"font.size": 7.5, "font.family": "DejaVu Sans"})
W, H = 4.7, 2.2
fig = plt.figure(figsize=(W, H))
ax = fig.add_axes([0, 0, 1, 1])
ax.set_xlim(0, W)
ax.set_ylim(0, H)
ax.axis("off")
ax.add_patch(Rectangle((0.1, 0.1), 2.0, 1.95, facecolor="0.93", edgecolor="black", lw=0.8))
ax.add_patch(Rectangle((2.6, 0.1), 2.0, 1.95, facecolor="0.93", edgecolor="black", lw=0.8))
ax.text(1.1, 1.85, "núcleo 0 (PRO_CPU)", ha="center", fontweight="bold")
ax.text(3.6, 1.85, "núcleo 1 (APP_CPU)", ha="center", fontweight="bold")
for y, t in ((1.3, "37c: sensores + media\nmóvil, cada 100 ms"), (0.8, "37d: ADC continuo\n20 kHz + disparo"),
             (0.3, "37e: robot simulado\n50 Hz (o la pila BLE)")):
    ax.add_patch(Rectangle((0.25, y - 0.12), 1.7, 0.42, facecolor="white", edgecolor="black", lw=0.6))
    ax.text(1.1, y + 0.09, t, ha="center", va="center", fontsize=6.8)
ax.add_patch(Rectangle((2.75, 0.3), 1.7, 1.3, facecolor="white", edgecolor="black", lw=0.6))
ax.text(3.6, 0.95, "loop():\nlv_timer_handler()\n+ lv_timer que vacía\nla cola\n(único que toca LVGL)",
        ha="center", va="center", fontsize=6.8)
for y in (1.4, 0.9, 0.4):
    ax.add_patch(FancyArrowPatch((1.95, y), (2.75, y), arrowstyle="->", mutation_scale=8, lw=0.8))
ax.text(2.35, 1.6, "colas", ha="center", fontsize=7)
fig.savefig(Path(__file__).parent / "png" / "37-nucleos.png", dpi=300)
print("png/37-nucleos.png")
