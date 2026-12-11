"""Figura 40-nat: el ESP32 como router con NAPT (proyecto 40c).

Un portátil de la red 192.168.4.0/24 (la del punto de acceso de la
placa) abre una conexión. La placa cambia la dirección y el puerto de
origen por los suyos de la red de casa y anota el cambio en su tabla;
la respuesta hace el camino inverso. Direcciones de ejemplo.
"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch  # noqa

plt.rcParams.update({"font.size": 7.5, "font.family": "DejaVu Sans"})
fig, ax = plt.subplots(figsize=(4.7, 3.0))
ax.set_xlim(0, 12)
ax.set_ylim(0, 7.4)
ax.axis("off")


def caja(x, y, w, h, texto, gris=False):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.05",
                                fc="0.88" if gris else "white",
                                ec="black", lw=0.9))
    ax.text(x + w / 2, y + h / 2, texto, ha="center", va="center",
            fontsize=7)


caja(0.1, 4.6, 2.5, 1.3, "Portátil\n192.168.4.2")
caja(4.6, 4.3, 2.8, 1.9, "ESP32 (40c)\nAP 192.168.4.1\nSTA 192.168.1.50\nNAPT", True)
caja(9.4, 4.6, 2.5, 1.3, "Router de casa\n192.168.1.1\n→ Internet")
ax.text(3.6, 6.5, "red 192.168.4.0/24\n(la del AP de la placa)",
        ha="center", fontsize=7)
ax.text(8.4, 6.5, "red 192.168.1.0/24\n(la de casa)", ha="center",
        fontsize=7)


def flecha(a, b, texto, dy):
    ax.add_patch(FancyArrowPatch(a, b, arrowstyle="-|>", mutation_scale=8,
                                 lw=0.8, color="black"))
    ax.text((a[0] + b[0]) / 2, a[1] + dy, texto, ha="center",
            va="center", fontsize=6.8)


flecha((2.7, 5.5), (4.5, 5.5), "orig.\n.4.2:51000", 0.45)
flecha((7.5, 5.5), (9.3, 5.5), "orig.\n.1.50:62001", 0.45)
flecha((9.3, 4.9), (7.5, 4.9), "dest.\n.1.50:62001", -0.45)
flecha((4.5, 4.9), (2.7, 4.9), "dest.\n.4.2:51000", -0.45)
filas = [("Tabla NAPT", "interior", "exterior"),
         ("TCP", "192.168.4.2:51000", "192.168.1.50:62001"),
         ("UDP", "192.168.4.3:40500", "192.168.1.50:62002")]
for i, (a, b, c) in enumerate(filas):
    y = 3.1 - 0.62 * i
    peso = "bold" if i == 0 else "normal"
    for x, t in ((2.2, a), (5.2, b), (8.6, c)):
        ax.text(x, y, t, ha="center", va="center", fontsize=7,
                weight=peso)
ax.add_patch(plt.Rectangle((1.2, 1.45), 9.6, 1.95, fill=False, lw=0.6,
                           ec="0.4"))
ax.text(6, 0.6, "Una sola radio y un solo canal: cada paquete cruza el "
        "aire dos veces", ha="center", fontsize=7)
fig.tight_layout()
salida = Path(__file__).parent / "png" / "40-nat.png"
fig.savefig(salida, dpi=300)
print(salida)
