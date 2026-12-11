"""Figura 25.2 — Los cuatro estados de un puente H: adelante, atrás, freno y rueda libre.

Cuatro interruptores (A alto, A bajo, B alto, B bajo); en negro grueso, el camino de la corriente del motor.
En rueda libre, la corriente que traía la bobina vuelve a la fuente por los diodos (decaimiento rápido).
Salida: png/25-puente-h-estados.png.
"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Circle

plt.rcParams.update({"font.size": 7.5, "font.family": "DejaVu Sans"})
fig, ejes = plt.subplots(2, 2, figsize=(4.7, 3.9))

# Nodos: V+ arriba (y=4), GND abajo (y=0), rama A en x=0, rama B en x=3, motor entre (0,2) y (3,2)
def interruptor(ax, x, y0, y1, cerrado):
    ax.plot([x, x], [y0, y0 + 0.3], color="0.5", lw=1)
    ax.plot([x, x], [y1 - 0.3, y1], color="0.5", lw=1)
    if cerrado:
        ax.plot([x, x], [y0 + 0.3, y1 - 0.3], color="0.5", lw=1)
    else:
        ax.plot([x, x + 0.35], [y0 + 0.3, y1 - 0.4], color="0.5", lw=1)


def puente(ax, titulo, estado, camino, nota):
    ax.set_xlim(-1.0, 4.0)
    ax.set_ylim(-1.1, 4.7)
    ax.axis("off")
    ax.plot([0, 3], [4, 4], color="0.5", lw=1)
    ax.plot([0, 3], [0, 0], color="0.5", lw=1)
    ax.text(1.5, 4.15, "V+", ha="center")
    ax.text(1.5, -0.35, "GND", ha="center", va="top")
    for (x, y0, y1), c, nombre in zip(((0, 2, 4), (0, 0, 2), (3, 2, 4), (3, 0, 2)), estado,
                                       ("A alto", "A bajo", "B alto", "B bajo")):
        interruptor(ax, x, y0, y1, c)
        ax.text(x - 0.15 if x == 0 else x + 0.15, (y0 + y1) / 2, nombre,
                ha="right" if x == 0 else "left", va="center", fontsize=7)
    ax.plot([0, 1.1], [2, 2], color="0.5", lw=1)
    ax.plot([1.9, 3], [2, 2], color="0.5", lw=1)
    ax.add_patch(Circle((1.5, 2), 0.4, fill=False, color="black"))
    ax.text(1.5, 2, "M", ha="center", va="center")
    for (xa, ya), (xb, yb) in zip(camino[:-1], camino[1:]):
        ax.annotate("", xy=(xb, yb), xytext=(xa, ya),
                    arrowprops=dict(arrowstyle="-|>", color="black", lw=1.8, shrinkA=0, shrinkB=0))
    ax.set_title(titulo, fontsize=7.5)
    ax.text(1.5, -1.05, nota, ha="center", fontsize=7)

o = 0.15  # separación del camino respecto al cable
puente(ejes[0, 0], "Adelante (IN1 = 1, IN2 = 0)", (1, 0, 0, 1),
       [(1.5, 3.85), (o, 3.85), (o, 2.15), (2.9, 2.15), (2.85, 0.15), (1.5, 0.15)], "")
puente(ejes[0, 1], "Atrás (IN1 = 0, IN2 = 1)", (0, 1, 1, 0),
       [(1.5, 3.85), (2.85, 3.85), (2.85, 2.15), (o, 2.15), (o, 0.15), (1.5, 0.15)], "")
puente(ejes[1, 0], "Freno (IN1 = IN2 = 1)", (0, 1, 0, 1),
       [(2.85, 2.15), (o, 2.15), (o, 0.15), (2.85, 0.15), (2.85, 1.9)],
       "motor en corto: la f.c.e.m. invierte i y frena")
puente(ejes[1, 1], "Rueda libre (IN1 = IN2 = 0)", (0, 0, 0, 0),
       [(o, 0.15), (o, 2.15), (2.85, 2.15), (2.85, 3.85), (1.5, 3.85)],
       "la corriente vuelve a V+ por los diodos")
fig.tight_layout()
salida = Path(__file__).parent / "png" / "25-puente-h-estados.png"
fig.savefig(salida, dpi=300)
print(salida)
