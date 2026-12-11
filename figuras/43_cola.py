"""Figura 43-cola: la cola persistente del proyecto 43b en LittleFS.

cola.dat crece por el final; cola.ptr apunta al primer registro sin
confirmar. Solo hay uno en vuelo: hasta que no llega su PUBACK no se
envía el siguiente, y el orden de llegada es el de medida.
"""
import matplotlib.pyplot as plt

from _mensajes import GRIS_CLARO, caja, guardar, limpiar

fig, ax = plt.subplots(figsize=(4.7, 1.9))
estados = ["conf."] * 3 + ["en vuelo"] + ["pendiente"] * 4 + ["cortado"]
x = 0.0
for i, e in enumerate(estados):
    relleno = {"conf.": "0.7", "en vuelo": "0.45",
               "pendiente": "white", "cortado": GRIS_CLARO}[e]
    w = 0.5
    caja(ax, x, 0.6, w, 0.5, f"#{i}", relleno=relleno)
    x += w
ax.text(0.75, 1.25, "confirmados", ha="center", fontsize=7)
ax.text(1.75, 1.25, "en vuelo", ha="center", fontsize=7)
ax.text(3.0, 1.25, "pendientes", ha="center", fontsize=7)
ax.text(4.25, 1.25, "a medias", ha="center", fontsize=7)
ax.annotate("cola.ptr = 3", xy=(1.5, 0.6), xytext=(1.0, 0.1),
            fontsize=7, arrowprops=dict(arrowstyle="-|>",
                                        color="black", lw=0.7))
ax.annotate("meter(): añade aquí", xy=(4.0, 0.6), xytext=(3.2, 0.1),
            fontsize=7, arrowprops=dict(arrowstyle="-|>",
                                        color="black", lw=0.7))
ax.text(4.6, 0.85, "→ se trunca\nal arrancar", fontsize=7, va="center")
ax.set_xlim(-0.05, 5.6)
ax.set_ylim(0, 1.45)
limpiar(ax)
guardar(fig, "43-cola.png")
