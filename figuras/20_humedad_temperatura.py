"""Figura 20-humedad-temperatura: lo que lee un sensor de humedad más caliente que el aire.

Aire a 25 °C. Si el sensor está ΔT grados por encima, la presión de vapor
es la misma, pero la de saturación es la de 25 + ΔT, así que lee
HR' = HR·es(25)/es(25 + ΔT). es(T) con Magnus (a = 17,62, b = 243,12 °C,
Sensirion, válido de −45 a 60 °C).
"""
import math

import matplotlib.pyplot as plt

import tiempos


def es(t):
    return 6.112 * math.exp(17.62 * t / (243.12 + t))


dts = [k * 0.05 for k in range(0, 101)]
fig, ax = plt.subplots(figsize=(4.7, 2.4))
for hr, ls in ((80, "-"), (50, "--"), (30, ":")):
    ax.plot(dts, [hr * es(25) / es(25 + d) for d in dts], ls, color="black", lw=1.0,
            label=f"aire a {hr} %HR")
ax.axvline(1, color="0.55", lw=0.6, ls="-.")
ax.text(1.08, 22, "1 K de\nautocalentamiento", fontsize=7, color="0.3")
ax.set_xlim(0, 5)
ax.set_ylim(15, 85)
ax.set_xlabel("exceso de temperatura del sensor sobre el aire, ΔT (K)")
ax.set_ylabel("humedad leída (%HR)")
ax.legend(loc="upper right", fontsize=7, frameon=False)
for lado in ("right", "top"):
    ax.spines[lado].set_visible(False)
fig.tight_layout()
fig.savefig(tiempos.AQUI / "png/20-humedad-temperatura.png", dpi=300)
