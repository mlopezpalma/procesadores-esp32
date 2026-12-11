"""Figura 51-fresnel: primera zona de Fresnel en un enlace de 10 km a 869,525 MHz.

Dos mástiles iguales sobre una Tierra con k = 4/3 (refracción estándar). La
zona es el elipsoide de radio rₙ(x) = √(λ·x·(d − x)/d); para que las pérdidas
se parezcan a las del espacio libre basta despejar el 60 % del radio. La altura
de los mástiles es la de calculos/cap51.py: 60 % del radio en el centro más el
abultamiento de la Tierra, d1·d2/(2kR). La escala vertical está exagerada.
"""
import sys
from pathlib import Path

import numpy as np
import matplotlib.pyplot as plt

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "python"))
from lora.aire import abultamiento_tierra, altura_minima_mastiles, longitud_onda  # noqa: E402

from _mensajes import guardar  # noqa: E402

F, D = 869.525e6, 10_000.0
lam = longitud_onda(F)
h = altura_minima_mastiles(D, F)
x = np.linspace(0, D, 400)
suelo = np.array([abultamiento_tierra(xi, D - xi) for xi in x])
r1 = np.sqrt(lam * x * (D - x) / D)
fig, ax = plt.subplots(figsize=(4.7, 2.5))
ax.fill_between(x / 1000, -6, suelo, color="0.8", lw=0)
ax.plot(x / 1000, suelo, color="black", lw=0.8)
ax.plot(x / 1000, h + r1, color="black", lw=0.8)
ax.plot(x / 1000, h - r1, color="black", lw=0.8)
ax.plot(x / 1000, h - 0.6 * r1, color="0.4", lw=0.7, ls="--")
ax.plot([0, D / 1000], [h, h], color="black", lw=0.6, ls=":")
for xm in (0, D / 1000):
    ax.plot([xm, xm], [0, h], color="black", lw=2)
radio = f"{r1.max():.1f}".replace(".", ",")
ax.text(5, h + r1.max() + 1, f"primera zona de Fresnel: radio {radio} m en el centro",
        ha="center", fontsize=7)
ax.annotate("60 % del radio", xy=(2.2, h - 0.6 * r1[88]), xytext=(2.6, 9), fontsize=7, color="0.3",
            arrowprops=dict(arrowstyle="-", lw=0.5, color="0.4"))
bulto = f"{suelo.max():.1f}".replace(".", ",")
ax.text(5, -4.2, f"abultamiento de la Tierra (k = 4/3): {bulto} m", ha="center", fontsize=7)
ax.text(0.15, h * 0.5, f"mástil\n{h:.0f} m", fontsize=7)
ax.set_xlim(-0.3, D / 1000 + 0.3)
ax.set_ylim(-6, h + r1.max() + 5)
ax.set_xlabel("distancia (km)", fontsize=7)
ax.set_ylabel("altura (m)", fontsize=7)
ax.tick_params(labelsize=7)
for lado in ("right", "top"):
    ax.spines[lado].set_visible(False)
fig.tight_layout()
guardar(fig, "51-fresnel.png")
