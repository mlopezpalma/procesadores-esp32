"""Figura 5.1 — PWM con ciclos de trabajo del 10, 50 y 90 % y su tensión media.

Esquema calculado (no medida): 3 periodos a 5 kHz entre 0 y 3,3 V. La línea discontinua es la media D·3,3 V,
que es lo que «ve» una carga lenta (un LED visto por el ojo, un motor, un filtro RC). Salida: png/05-pwm-ciclos.png.
"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

plt.rcParams.update({"font.size": 7.5, "font.family": "DejaVu Sans"})
VDD, T = 3.3, 0.2   # periodo en ms (5 kHz)
t = np.linspace(0, 3 * T, 3001)
fig, ejes = plt.subplots(3, 1, figsize=(4.7, 3.3), sharex=True)
for ax, d in zip(ejes, (0.1, 0.5, 0.9)):
    v = np.where((t % T) < d * T, VDD, 0)
    ax.plot(t, v, color="black", lw=0.9, drawstyle="steps-post")
    ax.axhline(d * VDD, color="0.4", ls="--", lw=0.8)
    ax.text(3 * T + 0.005, d * VDD, f"media {d * VDD:.2f} V".replace(".", ","), va="center", fontsize=7)
    ax.set_ylabel(f"D = {int(d * 100)} %")
    ax.set_ylim(-0.3, 3.8)
    ax.set_yticks([0, 3.3])
    ax.set_yticklabels(["0", "3,3"])
    ax.spines[["top", "right"]].set_visible(False)
ejes[0].annotate("", xy=(0, 3.6), xytext=(T, 3.6), arrowprops=dict(arrowstyle="<->", lw=0.6))
ejes[0].text(T / 2, 3.65, "T = 200 µs", ha="center", va="bottom", fontsize=7)
ejes[-1].set_xlabel("Tiempo (ms)")
fig.tight_layout(rect=(0, 0, 0.84, 1))
salida = Path(__file__).parent / "png" / "05-pwm-ciclos.png"
fig.savefig(salida, dpi=300)
print(salida)
