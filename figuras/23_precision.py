"""Figura 23-precision: qué quiere decir «2,5 m CEP».

Las hojas de datos de NEO-6M, NEO-M8N y ATGM336H dan una precisión
horizontal de 2,5 m CEP (círculo que contiene el 50 % de los fijos).
Simulación con error gaussiano circular de desviación σ por eje:
para esa distribución, CEP50 = 1,1774·σ y el radio del 95 % es
2,4477·σ (distribución de Rayleigh). Semilla fija: la figura es
reproducible.
"""
import math

import matplotlib.pyplot as plt
import numpy as np

import tiempos

CEP = 2.5
sigma = CEP / math.sqrt(2 * math.log(2))
r95 = sigma * math.sqrt(-2 * math.log(0.05))
rng = np.random.default_rng(23)
pts = rng.normal(0, sigma, size=(1000, 2))
dentro50 = np.mean(np.hypot(*pts.T) <= CEP) * 100
dentro95 = np.mean(np.hypot(*pts.T) <= r95) * 100
fig, ax = plt.subplots(figsize=(3.4, 3.2))
ax.scatter(pts[:, 0], pts[:, 1], s=1.5, color="0.45", lw=0)
for r, ls, txt in ((CEP, "-", f"CEP 50 %: {CEP:.1f} m ({dentro50:.0f} % de los puntos)"),
                   (r95, "--", f"95 %: {r95:.1f} m ({dentro95:.0f} % de los puntos)")):
    ax.add_patch(plt.Circle((0, 0), r, fill=False, color="black", lw=1, ls=ls))
    ax.plot([], [], color="black", ls=ls, lw=1, label=txt.replace(".", ","))
ax.plot(0, 0, "k+", ms=8)
ax.set_aspect("equal")
ax.set_xlim(-8, 8)
ax.set_ylim(-8, 9.5)
ax.set_xlabel("error este (m)")
ax.set_ylabel("error norte (m)")
ax.legend(loc="upper center", fontsize=7, frameon=False)
for lado in ("right", "top"):
    ax.spines[lado].set_visible(False)
fig.tight_layout()
fig.savefig(tiempos.AQUI / "png/23-precision.png", dpi=300)
