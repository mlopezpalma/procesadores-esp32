"""Figura 23-trilateracion: por qué hace falta un satélite más.

Ejemplo en el plano (dos coordenadas + el sesgo del reloj = tres
incógnitas, tres satélites). Las circunferencias continuas son las
distancias verdaderas y se cortan en el receptor. Las discontinuas
son las pseudodistancias medidas con un reloj de receptor adelantado:
todas crecen lo mismo (c·Δt) y ya no se cortan en un punto. El
receptor busca el Δt que las hace concurrir.
"""
import math

import matplotlib.pyplot as plt

import tiempos

sats = [(-6.0, 9.0), (7.0, 8.0), (1.0, -8.5)]
rx = (0.5, 1.0)
sesgo = 1.6                                   # c·Δt, mismas unidades
fig, ax = plt.subplots(figsize=(4.7, 3.6))
for i, (x, y) in enumerate(sats, 1):
    r = math.dist((x, y), rx)
    ax.add_patch(plt.Circle((x, y), r, fill=False, color="black", lw=0.9))
    ax.add_patch(plt.Circle((x, y), r + sesgo, fill=False, color="0.45",
                            lw=0.9, ls="--"))
    ax.plot(x, y, marker="s", color="black", ms=5)
    ax.text(x + 0.4, y + 0.4, f"satélite {i}", fontsize=7)
ax.plot(*rx, marker="o", color="black", ms=5)
ax.annotate("receptor\n(x, y)", rx, (rx[0] + 3.2, rx[1] - 3.0), fontsize=7,
            arrowprops=dict(arrowstyle="->", lw=0.6))
ax.plot([], [], color="black", lw=0.9, label="distancia verdadera ρ")
ax.plot([], [], color="0.45", lw=0.9, ls="--",
        label="pseudodistancia ρ + c·Δt")
leg = ax.legend(loc="lower left", fontsize=7, frameon=True,
                framealpha=1, edgecolor="white")
ax.set_xlim(-12, 14)
ax.set_ylim(-11, 14)
ax.set_aspect("equal")
ax.axis("off")
fig.tight_layout()
fig.savefig(tiempos.AQUI / "png/23-trilateracion.png", dpi=300)
