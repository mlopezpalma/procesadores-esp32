"""Figura 22-doppler: frecuencia de batido Doppler fd = 2v·f0/c en
función de la velocidad del blanco para el RCWL-0516 (portadora de
3,181 GHz, medida por J. Desbonnet) y para un radar de 24,125 GHz
(LD2410 y LD2450). Recuadro: la señal de batido de una mano a
1 m/s delante del RCWL-0516, unos 21 Hz.
"""
import matplotlib.pyplot as plt
import numpy as np

import tiempos

C = 299_792_458.0
v = np.linspace(0, 3, 100)
fig, ax = plt.subplots(figsize=(4.7, 2.5))
for f0, ls, nom in ((3.181e9, "-", "RCWL-0516, 3,181 GHz"),
                    (24.125e9, "--", "24,125 GHz (LD2410)")):
    ax.plot(v, 2 * v * f0 / C, color="black", ls=ls, lw=1.0, label=nom)
ax.set_xlabel("velocidad radial del blanco (m/s)")
ax.set_ylabel("frecuencia de batido (Hz)")
ax.set_xlim(0, 3)
ax.set_xticks([0, 0.5, 1, 1.5, 2, 2.5, 3])
ax.set_xticklabels(["0", "0,5", "1", "1,5", "2", "2,5", "3"])
ax.set_ylim(0, 500)
ax.legend(fontsize=7, frameon=False, loc="upper left")
for lado in ("right", "top"):
    ax.spines[lado].set_visible(False)
ins = ax.inset_axes([0.6, 0.2, 0.38, 0.28])
t = np.linspace(0, 0.2, 800)
fd = 2 * 1.0 * 3.181e9 / C
ins.plot(t * 1000, np.cos(2 * np.pi * fd * t), color="black", lw=0.7)
ins.set_xlabel("ms", fontsize=7, labelpad=1)
ins.set_yticks([])
ins.tick_params(labelsize=7)
ins.set_title(f"batido a 1 m/s: {fd:.1f} Hz".replace(".", ","),
              fontsize=7)
fig.tight_layout()
fig.savefig(tiempos.AQUI / "png/22-doppler.png", dpi=300)
