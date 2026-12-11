"""Figura 73 — La red Zigbee de la casa del capítulo 74.

El adaptador USB es el coordinador y está pinchado en el servidor (Zigbee2MQTT, Mosquitto y Home
Assistant). La luz 74b, enchufada, es router; el sensor 74a y el interruptor 74c, con pila, son
dispositivos finales dormidos, hijos de la luz. Línea continua: enlaces padre-hijo de la malla; de
trazos: el enlace (binding) del interruptor con la luz, que no pasa por el coordinador; de puntos:
USB y MQTT. Esquema, no a escala. Salida: png/73-red.png.
"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch

AQUI = Path(__file__).resolve().parent
plt.rcParams.update({"font.size": 7.5, "font.family": "DejaVu Sans"})
fig, ax = plt.subplots(figsize=(4.7, 2.9))
ax.set_xlim(0, 10)
ax.set_ylim(0, 6.2)
ax.axis("off")

ANCHO, ALTO = 2.9, 1.0
NODOS = {   # x, y, texto, gris de fondo
    "srv": (1.6, 5.0, "Servidor\nZigbee2MQTT · Mosquitto\nHome Assistant", "0.92"),
    "coord": (1.6, 2.6, "Coordinador\n(adaptador USB)", "0.75"),
    "luz": (5.2, 2.6, "Luz 74b\nrouter", "0.85"),
    "sensor": (8.4, 4.6, "Sensor 74a\nfinal dormido", "1.0"),
    "inter": (8.4, 0.6, "Interruptor 74c\nfinal dormido", "1.0"),
}
for x, y, t, g in NODOS.values():
    ax.add_patch(FancyBboxPatch((x - ANCHO / 2, y - ALTO / 2), ANCHO, ALTO,
                                boxstyle="round,pad=0.05", fc=g, ec="0.1", lw=0.9))
    ax.text(x, y, t, ha="center", va="center", fontsize=7)


def linea(p1, p2, estilo, flecha="-", curva=0.0):
    ax.add_patch(FancyArrowPatch(p1, p2, arrowstyle=flecha, mutation_scale=8, ls=estilo,
                                 lw=1.0, color="0.15", connectionstyle=f"arc3,rad={curva}"))


m = ANCHO / 2 + 0.05
linea((1.6, 4.45), (1.6, 3.15), ":")
ax.text(1.75, 3.8, "USB serie", fontsize=7)
linea((1.6 + m, 2.6), (5.2 - m, 2.6), "-")
ax.text(3.4, 1.75, "802.15.4", ha="center", fontsize=7)
linea((5.2 + 0.6, 3.15), (8.4 - 0.8, 4.05), "-")
ax.text(6.3, 3.75, "padre-hijo", ha="center", fontsize=7)
linea((5.2 + 0.6, 2.05), (8.4 - 0.8, 1.15), "-")
ax.text(7.15, 1.85, "padre-hijo", ha="left", fontsize=7)
linea((8.4 - m, 0.45), (4.9, 2.05), "--", flecha="-|>", curva=-0.3)
ax.text(4.4, 0.9, "Toggle (enlace)", ha="right", fontsize=7)
fig.tight_layout()
fig.savefig(AQUI / "png" / "74-red.png", dpi=300)
print("png/73-red.png")
