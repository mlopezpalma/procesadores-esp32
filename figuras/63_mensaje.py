"""Figura 63-mensaje: un mensaje del 59b atraviesa el primer tramo del
flujo del panel. A la derecha de cada nodo, cómo queda el objeto msg
al salir de él (lo que verías con un nodo debug que muestra el
mensaje entero).
"""
import matplotlib.pyplot as plt

from _mensajes import GRIS_CLARO, caja, limpiar, guardar

fig, ax = plt.subplots(figsize=(4.7, 3.2))
filas = [
    ("mqtt in\nlibro/+/temperatura",
     '{topic: "libro/a1b2c3/temperatura",\n'
     ' payload: {temp: 21.5, n: 17, rssi: -61},\n'
     ' qos: 1, retain: false, _msgid: "…"}'),
    ("function\nextraer-placa",
     '{topic: "a1b2c3", payload: 21.5,\n'
     ' placa: "a1b2c3", qos: 1, retain: false, …}'),
    ("filter (rbe)\nbanda 0,2 °C",
     "el mismo msg, solo si |21,5 − la última\n"
     "que dejó pasar para ese topic| ≥ 0,2"),
    ("ui-gauge y ui-chart",
     "la aguja en 21,5; la gráfica añade un\n"
     "punto a la serie «a1b2c3»"),
]
alto, paso = 0.55, 0.85
for i, (nodo, msg) in enumerate(filas):
    y = 3 - i * paso
    caja(ax, 0, y, 1.35, alto, nodo, relleno=GRIS_CLARO, tam=7)
    ax.text(1.5, y + alto / 2, msg, ha="left", va="center", fontsize=7,
            family="DejaVu Sans Mono")
    if i < len(filas) - 1:
        ax.annotate("", xy=(0.675, y - paso + alto), xytext=(0.675, y),
                    arrowprops=dict(arrowstyle="-|>", lw=0.8,
                                    color="black"))
ax.set_xlim(-0.05, 4.7)
ax.set_ylim(3 - 3 * paso - 0.1, 3.65)
limpiar(ax)
guardar(fig, "63-mensaje.png")
