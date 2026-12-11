"""Figura 46-consumo: corriente media de un sensor que anuncia cada T
segundos, según python/ble/enlace.py y las hipótesis de cap46.py:
TX LE a 0 dBm 130 mA (ESP32-C6, tabla 5-8), evento de 3 anuncios de
31 B, deep sleep 7 µA y un despertar SUPUESTO de 200 ms a 50 mA
(pendiente de medir). Eje derecho: días con una pila ideal de
1000 mAh (supuesta).
"""
import sys

import matplotlib.pyplot as plt
import numpy as np

import tiempos

sys.path.insert(0, str(tiempos.AQUI.parent / "python"))
from ble import enlace  # noqa: E402

q_ev = enlace.evento_anuncio_us(31) * 130 / 1000   # µC
T = np.geomspace(1, 600, 100)
radio = q_ev / T
ciclo = enlace.corriente_media_ua(200 * 50 + 3 * q_ev, T, 7.0)
fig, ax = plt.subplots(figsize=(4.7, 2.5))
ax.plot(T, ciclo, color="black", lw=1.1,
        label="deep sleep + despertar + 3 eventos")
ax.plot(T, radio + 7, color="black", ls="--", lw=1,
        label="solo la radio (cota inferior)")
ax.axhline(7, color="0.6", lw=0.7)
ax.text(1.1, 8.5, "deep sleep 7 µA", fontsize=7, color="0.3")
ax.set_xscale("log")
ax.set_yscale("log")
ax.set_xlabel("periodo entre datos T (s)")
ax.set_ylabel("corriente media (µA)")
ax.set_xticks([1, 10, 60, 600])
ax.set_xticklabels(["1", "10", "60", "600"])
ax.legend(fontsize=7, frameon=False, loc="upper right")
dias = ax.secondary_yaxis(
    "right", functions=(lambda i: 1000e3 / np.maximum(i, 1e-9) / 24,
                        lambda d: 1000e3 / np.maximum(d, 1e-9) / 24))
dias.set_ylabel("días con 1000 mAh")
for lado in ("top",):
    ax.spines[lado].set_visible(False)
fig.tight_layout()
fig.savefig(tiempos.AQUI / "png/46-consumo.png", dpi=300)
