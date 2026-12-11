"""Figura 77-geovalla: la salida y la vuelta del día de ejemplo, en metros alrededor de casa.

Círculo continuo: la geovalla de 300 m; discontinuo: 320 m, donde salta la salida
(histéresis de 20 m). Puntos: posiciones enviadas a SF7; los rombos, los envíos con
alarma. Coordenadas locales equirectangulares, como en el nodo.
"""
from _mensajes import guardar  # noqa: F401
import math

import matplotlib.pyplot as plt

from rastreador import simulacion as S
from rastreador.geovalla import local

ev = S.simular(62, 86_400)
fig, ax = plt.subplots(figsize=(4.7, 3.0))
a = [k * math.pi / 90 for k in range(181)]
ax.plot([300 * math.cos(x) for x in a], [300 * math.sin(x) for x in a], color="black", lw=0.9)
ax.plot([320 * math.cos(x) for x in a], [320 * math.sin(x) for x in a], color="black", lw=0.7, ls="--")
xs, ys = zip(*(local(*S.CASA, *S.ruta_ejemplo(t)) for t in range(8 * 3600, 9 * 3600, 30)))
ax.plot(xs, ys, color="0.7", lw=2, zorder=0)
env = [e for e in ev if e["envio"] and not e["alarma"]]
ex, ey = zip(*(local(*S.CASA, e["lat"], e["lon"]) for e in env))
ax.plot(ex, ey, "o", ms=2.2, color="black", label="envío")
al = [local(*S.CASA, e["lat"], e["lon"]) for e in ev if e["alarma"]]
ax.plot(*zip(*al), "D", ms=5, mfc="white", mec="black", label="envío con alarma")
ax.set_aspect("equal")
ax.set_xlim(-450, 1400)
ax.set_ylim(-400, 1000)
ax.set_xlabel("este (m)", fontsize=7)
ax.set_ylabel("norte (m)", fontsize=7)
ax.tick_params(labelsize=7)
ax.legend(fontsize=7, frameon=False, loc="lower right")
fig.tight_layout()
guardar(fig, "78-geovalla.png")
