"""Figura 46-rssi: distancia estimada por RSSI con el modelo
log-distancia (python/ble/rssi.py). Parámetros SUPUESTOS: A = −59 dBm
a 1 m, n = 2 y σ = 6 dB. Izquierda: RSSI simulado (puntos) y modelo
(línea). Derecha: mediana y percentiles 10-90 de la distancia
estimada con una lectura y con la media de 9 lecturas independientes.
"""
import sys

import matplotlib.pyplot as plt
import numpy as np

import tiempos

sys.path.insert(0, str(tiempos.AQUI.parent / "python"))
from ble import rssi  # noqa: E402

A, N, S = -59.0, 2.0, 6.0
g = np.random.default_rng(46)
d = np.geomspace(0.5, 10, 25)
fig, (a1, a2) = plt.subplots(1, 2, figsize=(4.7, 2.3))
for x in d:
    a1.plot(np.full(8, x), rssi.rssi_modelo(x, A, N)
            + g.normal(0, S, 8), ".", color="0.6", ms=2)
a1.plot(d, rssi.rssi_modelo(d, A, N), color="black", lw=1)
a1.set_xscale("log")
a1.set_xlabel("distancia real (m)")
a1.set_ylabel("RSSI (dBm)")
for k, gris, nom in ((1, "0.8", "1 lectura"), (9, "0.5", "media de 9")):
    s = rssi.simular(d, A, N, S, muestras=4000, k=k)
    a2.fill_between(d, s["p10"], s["p90"], color=gris, lw=0,
                    label=f"p10-p90, {nom}")
a2.plot(d, d, color="black", lw=1, label="estimación perfecta")
a2.set_xscale("log")
a2.set_yscale("log")
a2.set_xlabel("distancia real (m)")
a2.set_ylabel("distancia estimada (m)")
a2.legend(fontsize=7, frameon=False, loc="upper left")
for ax in (a1, a2):
    for lado in ("right", "top"):
        ax.spines[lado].set_visible(False)
    ax.set_xticks([0.5, 1, 2, 5, 10])
    ax.set_xticklabels(["0,5", "1", "2", "5", "10"])
a2.set_yticks([0.5, 1, 2, 5, 10, 20])
a2.set_yticklabels(["0,5", "1", "2", "5", "10", "20"])
fig.tight_layout()
fig.savefig(tiempos.AQUI / "png/46-rssi.png", dpi=300)
