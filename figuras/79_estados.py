"""Figura 78.x — Los estados de un aparato en el panel (panel_logica.c del proyecto 79a).

El interruptor de la pantalla solo enseña lo que el aparato ha confirmado. Una orden deja el aparato «pendiente»;
la respuesta (estado en …/estado o en el JSON de Zigbee2MQTT) lo devuelve a encendido o apagado; si en 3 s no llega,
pasa a «sin respuesta». La disponibilidad («offline») se marca aparte. Salida: png/78-estados.png.
"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

plt.rcParams.update({"font.size": 7.5, "font.family": "DejaVu Sans"})
fig, ax = plt.subplots(figsize=(4.7, 2.4))
ax.set_xlim(0, 10.2)
ax.set_ylim(0, 4.6)
ax.axis("off")
W, H = 2.6, 1.2
cajas = {"desc": (0.1, 2.6, "Desconocido\n(aún sin estado)"),
         "conf": (3.8, 2.6, "Encendido\no apagado\n(confirmado)"),
         "pend": (7.5, 2.6, "Pendiente\n«esperando\nrespuesta»"),
         "fallo": (7.5, 0.2, "Sin respuesta\n(fallo)")}
for x, y, t in cajas.values():
    ax.add_patch(FancyBboxPatch((x, y), W, H, boxstyle="round,pad=0.05", fc="0.92", ec="black", lw=1))
    ax.text(x + W / 2, y + H / 2, t, ha="center", va="center")


def flecha(a, b, texto, tx, ty):
    ax.annotate("", xy=b, xytext=a, arrowprops=dict(arrowstyle="-|>", lw=0.9, color="black"))
    if texto:
        ax.text(tx, ty, texto, ha="center", va="center", fontsize=7)


flecha((2.75, 3.15), (3.75, 3.15), "estado\nretenido", 3.25, 4.05)
flecha((6.45, 3.45), (7.45, 3.45), "orden …/set", 6.95, 4.0)
flecha((7.45, 2.85), (6.45, 2.85), "respuesta", 6.95, 2.4)
flecha((8.8, 2.55), (8.8, 1.35), "3 s sin\nrespuesta", 9.75, 1.95)
flecha((7.45, 0.8), (5.6, 2.55), "respuesta\ntardía", 5.75, 1.2)
ax.text(1.4, 1.0, "«offline», en cualquier estado:\n«no disponible» e interruptor\ndeshabilitado",
        ha="center", va="center", fontsize=7)
fig.tight_layout()
salida = Path(__file__).parent / "png" / "79-estados.png"
fig.savefig(salida, dpi=300)
print(salida)
