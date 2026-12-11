"""Figura 21-espectro: la misma vibración (48,3 Hz del motor, su
segundo armónico y 312 Hz de un rodamiento, en g) muestreada a 1 kHz
y a 200 Hz. A 200 Hz los 312 Hz aparecen en |312 − 2·200| = 88 Hz:
aliasing. Espectros con python/imu/espectro.py (Hann, 1024 muestras).
"""
import sys

import matplotlib.pyplot as plt
import numpy as np

import tiempos

sys.path.insert(0, str(tiempos.AQUI.parent / "python"))
from imu import espectro  # noqa: E402

comp = [(48.3, 0.20), (96.6, 0.05), (312.0, 0.08)]
fig, axs = plt.subplots(2, 1, figsize=(4.7, 3.2))
for ax, fs in zip(axs, (1000.0, 200.0)):
    t = np.arange(1024) / fs
    x = espectro.vibracion(t, comp, ruido=0.005)
    f, a = espectro.espectro(x, fs)
    ax.plot(f, a * 1000, color="black", lw=0.7)
    ax.set_xlim(0, 500)
    ax.set_ylim(0, 230)
    ax.axvline(fs / 2, color="0.5", lw=0.6, ls="--")
    ax.text(fs / 2 + (-5 if fs > 500 else 5), 170, f"fs/2 = {fs / 2:.0f} Hz", fontsize=7,
            ha="right" if fs > 500 else "left")
    ax.set_ylabel("amplitud (mg)")
    ax.text(250, 205, f"fs = {fs:.0f} Hz", ha="center", fontsize=7.5)
    for lado in ("right", "top"):
        ax.spines[lado].set_visible(False)
axs[0].annotate("312 Hz", (312, 80), (350, 140), fontsize=7,
                arrowprops=dict(arrowstyle="->", lw=0.6))
axs[0].annotate("48,3 Hz", (48.3, 200), (110, 180), fontsize=7,
                arrowprops=dict(arrowstyle="->", lw=0.6))
axs[1].annotate("alias de 312 Hz\nen 88 Hz", (88, 80), (160, 120),
                fontsize=7, arrowprops=dict(arrowstyle="->", lw=0.6))
axs[1].text(300, 60, "a 200 Hz no se ve nada\npor encima de 100 Hz",
            ha="center", fontsize=7, color="0.3")
axs[1].set_xlabel("frecuencia (Hz)")
fig.tight_layout()
fig.savefig(tiempos.AQUI / "png/21-espectro.png", dpi=300)
