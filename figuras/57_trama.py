"""Figura 57-trama: una MEDIDA de 57a byte a byte (13 B), construida
con esp32pc/tramas.py: t_ms = 123 456, temp = 45,67 °C, LED apagado,
secuencia 1. Todo little-endian salvo el CRC, que va alto-bajo como
en el proyecto 10b.
"""
import sys

import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle

import tiempos

sys.path.insert(0, str(tiempos.AQUI.parent / "python"))
from esp32pc import Medida, tramas  # noqa: E402

t = tramas.trama(1, tramas.datos_medida(Medida(123456, 45.67, False)))
campos = [("inicio", 1), ("largo", 1), ("sec.", 1), ("tipo", 1),
          ("t_ms (u32)", 4), ("temp\n(i16)", 2), ("LED", 1), ("CRC", 2)]
fig, ax = plt.subplots(figsize=(4.7, 1.55))
x = 0
for nombre, n in campos:
    gris = tiempos.GRIS_CLARO if nombre in ("inicio", "CRC") else "1.0"
    ax.add_patch(Rectangle((x, 0), n, 1, fc=gris, ec="black", lw=0.7))
    ax.text(x + n / 2, 0.5, " ".join(f"{b:02X}" for b in t[x:x + n]),
            ha="center", va="center", fontsize=7, family="monospace")
    ax.text(x + n / 2, 1.12, nombre, ha="center", va="bottom",
            fontsize=7)
    x += n
ax.annotate("", (1, -0.25), (11, -0.25),
            arrowprops=dict(arrowstyle="<->", lw=0.6))
ax.text(6, -0.55, "el CRC-16 cubre del largo al LED", ha="center",
        fontsize=7)
ax.set_xlim(-0.1, 13.1)
ax.set_ylim(-0.8, 1.8)
ax.axis("off")
fig.tight_layout()
fig.savefig(tiempos.AQUI / "png/57-trama.png", dpi=300)
