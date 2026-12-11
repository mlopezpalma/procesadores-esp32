"""Figura 61-linea: una línea del protocolo de InfluxDB, por partes.
La línea es como las que escribe el proyecto 61a (la genera el codificador
de Python, el mismo que comprueban las pruebas). Coma entre la medida
y las etiquetas, espacio antes de los campos y antes de la marca.
"""
import sys

import matplotlib.pyplot as plt

import tiempos
from _mensajes import limpiar, guardar

sys.path.insert(0, str(tiempos.AQUI.parent / "python"))
from series.protocolo_lineas import linea  # noqa: E402

# La del 61a con dos de sus cuatro campos, para que quepa a 7 pt.
ln = linea("ambiente", {"placa": "a1b2c3", "sala": "salon"},
           {"temp": 21.53, "hum": 48.2}, 1764766800)
med, resto = ln.split(",", 1)
etiq, resto = resto.split(" ", 1)
campos, marca = resto.split(" ")
partes = [(med, "medida"), (",", None), (etiq, "etiquetas\n(índice)"),
          (" ", None), (campos, "campos\n(valores)"), (" ", None),
          (marca, "marca de tiempo\n(s, precision=s)")]
fig = plt.figure(figsize=(4.7, 1.2))
ax = fig.add_axes([0, 0, 1, 1])
ax.set_xlim(0, 1)
ax.set_ylim(-0.3, 1.0)
ax.set_autoscale_on(False)             # que plot() no mueva los ejes
x = 0.0
inv = ax.transData.inverted()
for texto, nombre in partes:           # cada trozo se mide al dibujarlo
    t = ax.text(x, 0.6, texto.replace(" ", "\u00a0"), va="center",
                family="DejaVu Sans Mono", fontsize=7)
    fig.canvas.draw()
    w = t.get_window_extent().transformed(inv).width
    if nombre:
        ax.plot([x, x + w], [0.45, 0.45], color="black", lw=0.8)
        ax.text(x + w / 2, 0.36, nombre, ha="center", va="top",
                fontsize=7)
    else:
        ax.text(x + w / 2, 0.78, "coma" if texto == "," else
                "espacio", ha="center", fontsize=7, color="0.4")
    x += w
limpiar(ax)
guardar(fig, "61-linea.png")
