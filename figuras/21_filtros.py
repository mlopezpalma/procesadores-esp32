"""Figura 21-filtros: cabeceo verdadero y estimado con los mismos
datos sintéticos (python/imu). Entre 8 y 10 s una sacudida de 0,3 g
engaña al acelerómetro; el giróscopo solo deriva. Los tres filtros
arrancan en 0° y se calculan con python/imu/filtros.py.
"""
import sys

import matplotlib.pyplot as plt

import tiempos

sys.path.insert(0, str(tiempos.AQUI.parent / "python"))
from imu import filtros, sintetico  # noqa: E402

d = sintetico.generar()
dt = 1 / d["fs"]
t = d["t"]
acel = filtros.solo_acelerometro(d)
comp = filtros.ejecutar(filtros.Complementario(dt, 0.5, (0, 0)), d)
kal = filtros.ejecutar(filtros.Kalman(dt, (0, 0)), d)
mad = filtros.ejecutar(filtros.Madgwick(dt, 0.1, (0, 0)), d)
gir = filtros.solo_giroscopo(d, (d["alabeo"][0], d["cabeceo"][0]))

fig, (a1, a2) = plt.subplots(2, 1, figsize=(4.7, 3.6), sharex=True,
                             gridspec_kw={"height_ratios": [1.3, 1]})
a1.axvspan(8, 10, color="0.9", lw=0)
a1.plot(t, acel[:, 1], color="0.7", lw=0.5, label="solo acelerómetro")
a1.plot(t, gir[:, 1], color="0.45", lw=0.8, ls=":",
        label="solo giróscopo")
a1.plot(t, d["cabeceo"], color="black", lw=1.4, label="verdad")
a1.plot(t, kal[:, 1], color="black", lw=0.7, ls="--", label="Kalman")
a1.set_ylabel("cabeceo (°)")
a1.set_ylim(-35, 35)
a1.text(9, 30, "sacudida", ha="center", fontsize=7)
a1.legend(fontsize=7, frameon=False, ncol=2, loc="lower left")
for est, ls, nom in ((comp, "-", "complementario"), (kal, "--", "Kalman"),
                     (mad, ":", "Madgwick")):
    a2.plot(t, est[:, 1] - d["cabeceo"], color="black", lw=0.8, ls=ls,
            label=nom)
a2.axvspan(8, 10, color="0.9", lw=0)
a2.axhline(0, color="0.6", lw=0.5)
a2.set_ylim(-6, 6)
a2.set_ylabel("error (°)")
a2.set_xlabel("tiempo (s)")
a2.set_xlim(0, 16)
a2.legend(fontsize=7, frameon=False, ncol=3, loc="upper right")
for ax in (a1, a2):
    for lado in ("right", "top"):
        ax.spines[lado].set_visible(False)
fig.tight_layout()
fig.savefig(tiempos.AQUI / "png/21-filtros.png", dpi=300)
