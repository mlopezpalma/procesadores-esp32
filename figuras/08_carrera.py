"""Figura 8.4 — Condición de carrera paso a paso (caso 8).

Dos tareas, una en cada núcleo, ejecutan `contador = contador + 1`, que el compilador traduce a tres instrucciones:
cargar en un registro, sumar 1 y guardar. Si las dos cargan antes de que ninguna guarde, las dos guardan el mismo
valor y se pierde un incremento. Esquema de una ejecución posible, no medida. Salida: png/08-carrera.png.
"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle

plt.rcParams.update({"font.size": 7.5, "font.family": "DejaVu Sans"})
W, H = 4.7, 2.9
fig = plt.figure(figsize=(W, H))
ax = fig.add_axes([0, 0, 1, 1])
ax.set_xlim(0, W)
ax.set_ylim(0, H)
ax.axis("off")
pasos = [  # (núcleo 0, núcleo 1, memoria tras el paso)
    ("carga r = 41", "", "41"),
    ("", "carga r = 41", "41"),
    ("r = r + 1 → 42", "", "41"),
    ("", "r = r + 1 → 42", "41"),
    ("guarda 42", "", "42"),
    ("", "guarda 42", "42  (debía ser 43)"),
]
cols = [(0.05, 0.45, "Paso"), (0.5, 1.45, "Núcleo 0 (tarea A)"), (1.95, 1.45, "Núcleo 1 (tarea B)"),
        (3.4, 1.25, "contador en SRAM")]
fila_h = 0.33
y0 = H - 0.12 - fila_h
for x, w, t in cols:
    ax.add_patch(Rectangle((x, y0), w, fila_h, facecolor="0.75", edgecolor="black", lw=0.6))
    ax.text(x + w / 2, y0 + fila_h / 2, t, ha="center", va="center", fontweight="bold", fontsize=7)
for i, (a, b, m) in enumerate(pasos):
    y = y0 - (i + 1) * fila_h
    textos = (str(i + 1), a, b, m)
    for (x, w, _), t in zip(cols, textos):
        gris = "0.9" if (t and x in (0.5, 1.95)) else "white"
        if x == 3.4 and i == len(pasos) - 1:
            gris = "0.6"
        ax.add_patch(Rectangle((x, y), w, fila_h, facecolor=gris, edgecolor="black", lw=0.5))
        ax.text(x + w / 2, y + fila_h / 2, t, ha="center", va="center", fontsize=7)
ax.text(0.05, 0.12, "Las dos tareas leyeron 41 antes de que ninguna escribiera: se pierde un incremento.",
        fontsize=7, va="center")
salida = Path(__file__).parent / "png" / "08-carrera.png"
fig.savefig(salida, dpi=300)
print(salida)
