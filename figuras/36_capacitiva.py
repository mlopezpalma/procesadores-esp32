"""Figura 36.2 — Panel capacitivo: autocapacidad (FT6236, CST816) frente a capacidad mutua (GT911).

Izquierda: cada electrodo se mide contra tierra; el dedo añade Cf en paralelo y la capacidad SUBE.
Derecha: se excita una fila (Tx) y se mide la carga que llega a una columna (Rx); el dedo desvía
parte del campo a tierra y la capacidad mutua Cm BAJA. Se puede medir cada cruce: varios dedos sin fantasmas.
Salida: png/36-capacitiva.png.
"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Ellipse

plt.rcParams.update({"font.size": 7.5, "font.family": "DejaVu Sans"})
fig, (a, b) = plt.subplots(1, 2, figsize=(4.7, 2.4))
for ax in (a, b):
    ax.set_xlim(0, 5)
    ax.set_ylim(0, 4)
    ax.axis("off")
# Autocapacidad
a.set_title("Autocapacidad", fontsize=8)
a.add_patch(Rectangle((1.5, 1.6), 2, 0.25, color="0.3"))
a.text(2.5, 1.35, "electrodo", ha="center", fontsize=7)
a.add_patch(Rectangle((0.5, 2.0), 4, 0.2, facecolor="0.9", edgecolor="black", lw=0.5))
a.text(4.6, 2.05, "vidrio", fontsize=7, ha="right", va="bottom")
a.add_patch(Ellipse((2.5, 2.9), 1.2, 0.8, facecolor="0.75", edgecolor="black", lw=0.6))
a.text(2.5, 2.9, "dedo", ha="center", va="center", fontsize=7)
a.annotate("", xy=(2.5, 1.9), xytext=(2.5, 2.5), arrowprops=dict(arrowstyle="<->", lw=0.7))
a.text(2.75, 2.25, "Cf", fontsize=7)
a.plot([2.5, 2.5], [1.6, 0.9], color="black", lw=0.8)
a.text(2.7, 1.0, "Cp a tierra", fontsize=7)
a.plot([2.2, 2.8], [0.9, 0.9], color="black", lw=1)
a.plot([2.3, 2.7], [0.8, 0.8], color="black", lw=1)
a.text(2.5, 0.3, "C medida = Cp + Cf: sube", ha="center", fontsize=7)
# Mutua
b.set_title("Capacidad mutua", fontsize=8)
b.add_patch(Rectangle((0.8, 1.6), 1.3, 0.25, color="0.3"))
b.add_patch(Rectangle((2.9, 1.6), 1.3, 0.25, color="0.6"))
b.text(1.45, 1.35, "Tx (fila)", ha="center", fontsize=7)
b.text(3.55, 1.35, "Rx (columna)", ha="center", fontsize=7)
for k in range(4):
    b.annotate("", xy=(3.0 + 0.05 * k, 1.85), xytext=(2.0 - 0.05 * k, 1.85),
               arrowprops=dict(arrowstyle="->", lw=0.5, connectionstyle=f"arc3,rad=-{0.5 + 0.25 * k}"))
b.text(2.5, 1.0, "Cm", ha="center", fontsize=7)
b.add_patch(Ellipse((2.5, 3.2), 1.2, 0.7, facecolor="0.75", edgecolor="black", lw=0.6))
b.text(2.5, 3.2, "dedo", ha="center", va="center", fontsize=7)
b.text(2.5, 0.3, "parte del campo va al dedo: Cm baja", ha="center", fontsize=7)
fig.tight_layout()
salida = Path(__file__).parent / "png" / "36-capacitiva.png"
fig.savefig(salida, dpi=300)
print(salida)
