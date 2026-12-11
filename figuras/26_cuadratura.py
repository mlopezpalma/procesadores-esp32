"""Figura 26.1 — Señales A y B de un encoder en cuadratura y la cuenta x4.

El eje gira hacia delante, se para y vuelve atrás. A adelanta a B un cuarto de periodo
(90°) en un sentido y la retrasa en el otro. Cada flanco de A o de B suma o resta 1.
Salida: png/26-cuadratura.png.
"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

plt.rcParams.update({"font.size": 7.5, "font.family": "DejaVu Sans"})
# Fase eléctrica del encoder (1 = un periodo de A): sube hasta 2,5 y vuelve a 1,0
t = np.linspace(0, 10, 4001)
fase = np.interp(t, [0, 5, 6, 10], [0, 2.5, 2.5, 1.0])
A = ((fase % 1.0) < 0.5).astype(float)
B = (((fase - 0.25) % 1.0) < 0.5).astype(float)
cuenta = np.floor(fase * 4 + 1e-9)
fig, ejes = plt.subplots(3, 1, figsize=(4.7, 2.9), sharex=True,
                         gridspec_kw={"height_ratios": [1, 1, 1.6]})
for ax, y, nombre in zip(ejes[:2], (A, B), ("A", "B")):
    ax.plot(t, y, color="black", lw=0.9, drawstyle="steps-post")
    ax.set_ylim(-0.2, 1.3)
    ax.set_yticks([0, 1])
    ax.set_ylabel(nombre, rotation=0, ha="right", va="center")
ejes[2].plot(t, cuenta, color="black", lw=0.9, drawstyle="steps-post")
ejes[2].set_ylabel("cuenta x4", rotation=0, ha="right", va="center")
ejes[2].axvspan(5, 6, color="0.88", lw=0)
ejes[2].text(5.5, 1.2, "parado", ha="center", fontsize=7)
ejes[2].text(2.3, 7.6, "adelante: A va 90° por delante de B", fontsize=7)
ejes[2].text(6.3, 7.6, "atrás: B va por delante", fontsize=7)
ejes[2].set_ylim(-0.5, 9.5)
ejes[2].set_xlabel("Tiempo (unidades arbitrarias)")
for ax in ejes:
    ax.spines[["top", "right"]].set_visible(False)
fig.tight_layout()
salida = Path(__file__).parent / "png" / "26-cuadratura.png"
fig.savefig(salida, dpi=300)
print(salida)
