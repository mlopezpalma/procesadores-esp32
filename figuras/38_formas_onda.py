"""Figura 38.2 — Esquema CUALITATIVO de las formas de onda de un píxel: refresco completo frente a parcial.

En el completo el controlador alterna varias fases de tensión positiva y negativa sobre todos los píxeles
(se ve parpadear) para borrar la historia; en el parcial solo aplica la fase que lleva cada píxel de su
color anterior al nuevo, y nada a los que no cambian. Las amplitudes y duraciones reales están en la tabla
de formas de onda (LUT) del SSD1680 y del panel; aquí solo se dibuja la idea. Escala de tiempos según los
3 s y 0,3 s de la hoja de datos del GDEY029T94.
Salida: png/38-formas-onda.png.
"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

plt.rcParams.update({"font.size": 7.5, "font.family": "DejaVu Sans"})
fig, (a, b) = plt.subplots(2, 1, figsize=(4.7, 2.5), sharex=True)
t = np.linspace(0, 3.2, 3201)
fases = [(0.0, 0.4, 1), (0.4, 0.8, -1), (0.8, 1.2, 1), (1.2, 1.6, -1), (1.6, 2.2, 1), (2.2, 3.0, -1)]
v = np.zeros_like(t)
for t0, t1, s in fases:
    v[(t >= t0) & (t < t1)] = s
a.plot(t, v, color="black", lw=0.9, drawstyle="steps-post")
a.set_ylabel("completo")
a.text(3.05, 0.3, "≈ 3 s", fontsize=7)
vp = np.where((t >= 0) & (t < 0.3), -1.0, 0.0)
b.plot(t, vp, color="black", lw=0.9, drawstyle="steps-post", label="píxel que cambia")
b.plot(t, np.zeros_like(t) + 0.08, color="0.6", lw=0.9, label="píxel que no cambia")
b.set_ylabel("parcial")
b.text(0.35, -0.7, "≈ 0,3 s", fontsize=7)
b.legend(frameon=False, fontsize=7, loc="upper right")
b.set_xlabel("tiempo (s)")
for ax in (a, b):
    ax.set_yticks([-1, 0, 1])
    ax.set_yticklabels(["−V", "0", "+V"])
    ax.set_ylim(-1.4, 1.4)
    ax.spines[["top", "right"]].set_visible(False)
fig.tight_layout()
fig.savefig(Path(__file__).parent / "png" / "38-formas-onda.png", dpi=300)
print("png/38-formas-onda.png")
