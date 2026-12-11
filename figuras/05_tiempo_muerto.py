"""Figura 5.3 — Salidas complementarias del MCPWM con tiempo muerto.

Esquema calculado con los valores de 05c-mcpwm-tiempo-muerto: periodo 50 µs (20 kHz), ciclo del 40 % y tiempo muerto
de 1 µs (exagerado a 3 µs en el dibujo para que se vea, y así se indica). Salida: png/05-tiempo-muerto.png.
"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

plt.rcParams.update({"font.size": 7.5, "font.family": "DejaVu Sans"})
T, D, tm = 50.0, 0.4, 3.0     # µs; tm exagerado para el dibujo
t = np.linspace(0, 2 * T, 4001)
fase = t % T
base = (fase < D * T).astype(float)
alto = ((fase >= tm) & (fase < D * T)).astype(float)
bajo = ((fase >= D * T + tm) & (fase < T)).astype(float)
fig, ejes = plt.subplots(3, 1, figsize=(4.7, 3.0), sharex=True)
for ax, y, nombre in zip(ejes, (base, alto, bajo), ("base (comparador)", "PIN_ALTO", "PIN_BAJO")):
    ax.plot(t, y, color="black", lw=0.9, drawstyle="steps-post")
    ax.set_ylim(-0.2, 1.4)
    ax.set_yticks([0, 1])
    ax.set_ylabel(nombre, rotation=0, ha="right", va="center")
    ax.spines[["top", "right"]].set_visible(False)
for x0 in (0, D * T, T, T + D * T):
    for ax in ejes[1:]:
        ax.axvspan(x0, x0 + tm, color="0.85", lw=0)
ejes[1].text(tm + 0.5, 1.12, "tiempo muerto: los dos a 0", fontsize=7)
ejes[2].set_xlabel("Tiempo (µs)\n(tiempo muerto dibujado de 3 µs; el programa usa 1 µs)")
fig.tight_layout()
salida = Path(__file__).parent / "png" / "05-tiempo-muerto.png"
fig.savefig(salida, dpi=300)
print(salida)
