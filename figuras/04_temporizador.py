"""Figura 4.2 — Cómo cuenta un temporizador hardware con alarma y recarga automática.

Dibujo esquemático (no medida): contador a 1 MHz, alarma en 1000 ticks (1 ms), recarga a 0, ISR en cada alarma
y la salida que la ISR conmuta (onda de 500 Hz). Salida: png/04-temporizador.png.
"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

plt.rcParams.update({"font.size": 7.5, "font.family": "DejaVu Sans"})
t = np.linspace(0, 4, 4001)          # ms
cuenta = (t % 1.0) * 1000           # ticks
salida = np.floor(t) % 2            # conmuta en cada alarma

fig, (a1, a2, a3) = plt.subplots(3, 1, figsize=(4.7, 3.4), sharex=True,
                                 gridspec_kw={"height_ratios": [2.2, 0.8, 1]})
a1.plot(t, cuenta, color="black", lw=0.9)
a1.axhline(1000, color="0.45", ls="--", lw=0.7)
a1.text(0.05, 1030, "valor de alarma = 1000 ticks", fontsize=7, color="0.3")
a1.set_ylabel("Contador\n(ticks de 1 µs)")
a1.set_ylim(0, 1250)
a1.annotate("recarga a 0", xy=(1.0, 0), xytext=(1.25, 450), fontsize=7, arrowprops=dict(arrowstyle="->", lw=0.6))
for k in range(1, 4):
    a2.vlines(k, 0, 1, color="black", lw=1.2)
a2.set_ylim(0, 1.3)
a2.set_yticks([])
a2.set_ylabel("ISR", rotation=0, labelpad=14)
a3.step(t, salida, where="post", color="black", lw=0.9)
a3.set_yticks([0, 1])
a3.set_yticklabels(["0", "1"])
a3.set_ylabel("PIN_ONDA")
a3.set_xlabel("Tiempo (ms)")
for a in (a1, a2, a3):
    a.spines[["top", "right"]].set_visible(False)
fig.tight_layout()
salida_png = Path(__file__).parent / "png" / "04-temporizador.png"
fig.savefig(salida_png, dpi=300)
print(salida_png)
