"""Figura 64 — Diagrama de bloques de un biquad en forma directa II
traspuesta: tres productos por b0, b1, b2, dos por −a1, −a2, dos
retardos z⁻¹ (los estados s1 y s2) y tres sumadores.
  y = b0·x + s1;  s1 ← b1·x − a1·y + s2;  s2 ← b2·x − a2·y.
Dibujo hecho con matplotlib. Salida: png/64-biquad.png.
"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Circle, Polygon, Rectangle

plt.rcParams.update({"font.size": 7.5, "font.family": "DejaVu Sans"})
fig, ax = plt.subplots(figsize=(4.7, 2.9))
ax.set_xlim(0, 10)
ax.set_ylim(0, 6.2)
ax.axis("off")
F = dict(arrowstyle="-|>", lw=0.8, color="black", mutation_scale=7)


def flecha(a, b):
    ax.annotate("", b, a, arrowprops=F)


def linea(*pts):
    xs, ys = zip(*pts)
    ax.plot(xs, ys, color="black", lw=0.8)


def suma(x, y):
    ax.add_patch(Circle((x, y), 0.22, fill=False, lw=0.8))
    ax.text(x, y, "+", ha="center", va="center", fontsize=8)


def ganancia(x, y, texto, hacia="derecha"):
    d = 0.35 if hacia == "derecha" else -0.35
    ax.add_patch(Polygon([(x - d, y + 0.28), (x - d, y - 0.28),
                          (x + d, y)], closed=True, fill=False, lw=0.8))
    ax.text(x, y + 0.45, texto, ha="center", fontsize=7.5)


def retardo(x, y):
    ax.add_patch(Rectangle((x - 0.35, y - 0.25), 0.7, 0.5, fill=False,
                           lw=0.8))
    ax.text(x, y, "z⁻¹", ha="center", va="center")


xc, xs = 1.0, 6.0          # columna de entrada y de sumadores
ys = [5.2, 3.2, 1.2]       # filas: b0, b1, b2
xy = 8.6                   # columna de la salida
ax.text(0.2, 5.2, "x[n]", va="center")
linea((0.7, 5.2), (xc, 5.2), (xc, 1.2))
for y, t in zip(ys, ("b0", "b1", "b2")):
    linea((xc, y), (2.6, y))
    ganancia(3.0, y, t)
    flecha((3.35, y), (xs - 0.22, y))
for y in ys:
    suma(xs, y)
flecha((xs + 0.22, 5.2), (9.6, 5.2))
ax.text(9.65, 5.2, "y[n]", va="center")
linea((xy, 5.2), (xy, 1.2))
for y, t in zip(ys[1:], ("−a1", "−a2")):
    linea((xy, y), (7.6, y))
    ganancia(7.25, y, t, "izquierda")
    flecha((6.9, y), (xs + 0.22, y))
for y0, y1, s in ((3.2, 5.2, "s1"), (1.2, 3.2, "s2")):
    retardo(xs, (y0 + y1) / 2)
    flecha((xs, y0 + 0.22), (xs, (y0 + y1) / 2 - 0.25))
    flecha((xs, (y0 + y1) / 2 + 0.25), (xs, y1 - 0.22))
    ax.text(xs + 0.5, (y0 + y1) / 2, s, va="center", fontsize=7.5)
ax.text(5.0, 0.3, "5 productos, 4 sumas y 2 estados por muestra",
        ha="center", fontsize=7.5)
fig.tight_layout()
salida = Path(__file__).parent / "png" / "64-biquad.png"
fig.savefig(salida, dpi=300)
print(salida)
