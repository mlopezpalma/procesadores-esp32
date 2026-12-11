"""Figura 44-alcance: potencia recibida frente a distancia.

Mismas hipótesis que calculos/cap44.py: 21 dBm, antenas de 0 dBi,
2,437 GHz. Espacio libre (n = 2) y un interior típico (n = 3); la
sensibilidad de 802.11b a 1 Mbit/s del ESP32-C3 (−98,4 dBm) y la de
LR, unos 4 dB mejor (guía de ESP-IDF). El margen de 10 dB se marca
por encima de cada sensibilidad.
"""
import math

import matplotlib.pyplot as plt

from _mensajes import guardar

PTX, F, C = 21.0, 2.437e9, 299_792_458
fspl1 = 20 * math.log10(4 * math.pi * F / C)
d = [10 ** (k / 50) for k in range(0, 201)]      # 1 m … 10 km
fig, ax = plt.subplots(figsize=(4.7, 2.6))
for n, ls, txt in ((2, "-", "espacio libre (n = 2)"),
                   (3, "--", "interior (n = 3, hipótesis)")):
    ax.plot(d, [PTX - fspl1 - 10 * n * math.log10(x) for x in d], ls,
            color="black", lw=1.0, label=txt)
for s, txt, va in ((-98.4, "sensibilidad 802.11b, 1 Mbit/s", "bottom"),
                   (-102.4, "sensibilidad LR (≈ 4 dB mejor)", "top")):
    ax.axhline(s, color="0.5", lw=0.7, ls=":")
    ax.axhline(s + 10, color="0.75", lw=0.6)
    ax.text(1.2, s + (0.6 if va == "bottom" else -0.6), txt, fontsize=7,
            va=va, color="0.3")
ax.text(1.2, -88.4 + 0.5, "+ margen de 10 dB", fontsize=7, va="bottom",
        color="0.4")
ax.set_xscale("log")
ax.set_xlim(1, 10000)
ax.set_ylim(-112, 0)
ax.set_xlabel("distancia (m)")
ax.set_ylabel("potencia recibida (dBm)")
ax.legend(fontsize=7, frameon=False, loc="upper right")
for lado in ("right", "top"):
    ax.spines[lado].set_visible(False)
fig.tight_layout()
guardar(fig, "44-alcance.png")
