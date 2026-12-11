"""Figura 49-roles: una red Thread con todos sus papeles.

Líder (es también router), routers, REED (dispositivo que podría ser
router y de momento es hijo), FED, MED, SED y SSED, y el border
router hacia la red WiFi/Ethernet. Los routers forman la malla
(líneas gruesas); cada hijo cuelga de un solo padre (línea fina).
Fuente de los papeles: openthread.io, Thread Primer, «Node Roles and
Types»; SSED: Thread 1.2 con CSL (IEEE 802.15.4-2015).
"""
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import RegularPolygon  # noqa: E402

AQUI = Path(__file__).resolve().parent

routers = {"L": (0.50, 0.62), "R1": (0.20, 0.72), "R2": (0.80, 0.72),
           "R3": (0.33, 0.35), "BR": (0.72, 0.35)}
malla = [("L", "R1"), ("L", "R2"), ("L", "R3"), ("L", "BR"),
         ("R1", "R3"), ("R2", "BR"), ("R3", "BR")]
hijos = {"REED": ((0.05, 0.95), "R1"), "FED": ((0.33, 0.95), "R1"),
         "MED": ((0.95, 0.95), "R2"), "SED": ((0.10, 0.12), "R3"),
         "SSED": ((0.50, 0.12), "R3"), "SED ": ((1.00, 0.58), "R2")}
fig, ax = plt.subplots(figsize=(4.7, 3.4))
for a, b in malla:
    (x1, y1), (x2, y2) = routers[a], routers[b]
    ax.plot([x1, x2], [y1, y2], color="black", lw=1.6, zorder=1)
for nombre, ((x, y), padre) in hijos.items():
    px, py = routers[padre]
    estilo = ":" if nombre.strip() in ("SED", "SSED") else "-"
    ax.plot([x, px], [y, py], color="0.45", lw=0.8, ls=estilo,
            zorder=1)
    ax.add_patch(plt.Circle((x, y), 0.045, facecolor="white",
                            edgecolor="black", lw=0.8, zorder=2))
    ax.text(x, y - 0.075, nombre.strip(), ha="center", va="top",
            fontsize=7)
etiquetas = {"L": "Líder", "R1": "Router", "R2": "Router",
             "R3": "Router", "BR": "Border router"}
for k, (x, y) in routers.items():
    gris = "0.2" if k == "L" else "0.6"
    ax.add_patch(RegularPolygon((x, y), 5, radius=0.06,
                                    facecolor=gris, edgecolor="black",
                                    zorder=3))
    dy = -0.10 if k in ("BR", "R3") else 0.03
    ax.text(x + 0.07, y + dy, etiquetas[k], fontsize=7, va="bottom")
ax.plot([0.72, 0.86], [0.35, 0.20], color="black", lw=1.0, ls="--")
ax.add_patch(plt.Rectangle((0.84, 0.06), 0.20, 0.13, facecolor="0.9",
                           edgecolor="black", lw=0.6))
ax.text(0.94, 0.125, "WiFi /\nEthernet", ha="center", va="center",
        fontsize=7)
ax.text(0.0, -0.06, "Línea gruesa: malla de routers.  Fina: hijo con "
        "radio siempre encendida.\nPunteada: hijo dormido, que "
        "sondea a su padre.", fontsize=7, color="0.3", va="top")
ax.set_xlim(-0.05, 1.10)
ax.set_ylim(-0.20, 1.05)
ax.set_aspect("equal")
ax.axis("off")
fig.tight_layout()
fig.savefig(AQUI / "png/49-roles.png", dpi=300)
