"""Figura 22-sonido: velocidad del sonido en aire seco,
c = √(γ·R·T/M), y error de un medidor que supone 343 m/s cuando el
blanco está a 2 m, en función de la temperatura del aire.
"""
import math

import matplotlib.pyplot as plt
import numpy as np

import tiempos


def c(T):
    return np.sqrt(1.4 * 8.314462 * (T + 273.15) / 0.0289645)


T = np.linspace(-10, 40, 100)
fig, (a1, a2) = plt.subplots(1, 2, figsize=(4.7, 2.2))
a1.plot(T, c(T), color="black", lw=1)
a1.set_xlabel("temperatura (°C)")
a1.set_ylabel("c (m/s)")
tvuelo = 2 * 2.0 / c(T)
a2.plot(T, (343 * tvuelo / 2 - 2.0) * 100, color="black", lw=1)
a2.axhline(0, color="0.6", lw=0.5)
a2.set_xlabel("temperatura (°C)")
a2.set_ylabel("error a 2 m con 343 m/s (cm)")
for ax in (a1, a2):
    for lado in ("right", "top"):
        ax.spines[lado].set_visible(False)
fig.tight_layout()
fig.savefig(tiempos.AQUI / "png/22-sonido.png", dpi=300)
_ = math
