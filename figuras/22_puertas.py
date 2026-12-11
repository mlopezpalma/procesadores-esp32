"""Figura 22-puertas: energía de cada puerta de distancia (0,75 m)
en la trama de ingeniería de ejemplo del protocolo del LD2410
(V1.02, p. 19), decodificada con python/radar/ld2410.py, frente a
la sensibilidad de fábrica de cada puerta (pp. 15-16). Una puerta
detecta cuando su energía supera su umbral.
"""
import sys

import matplotlib.pyplot as plt
import numpy as np

import tiempos

sys.path.insert(0, str(tiempos.AQUI.parent / "python"))
from radar import ld2410  # noqa: E402

trama = bytes.fromhex(
    "F4F3F2F12300 01AA031E003C0000390000 0808 3C2205030304030605"
    " 000039101306060804 0305 5500 F8F7F6F5".replace(" ", ""))
r = ld2410.Lector().meter(trama)[0]
umbral_mov = [50, 50, 40, 30, 20, 15, 15, 15, 15]
umbral_rep = [None, None, 40, 40, 30, 30, 20, 20, 20]
k = np.arange(9)
fig, axs = plt.subplots(1, 2, figsize=(4.7, 2.4), sharey=True)
for ax, e, u, tit in ((axs[0], r["energias_mov"], umbral_mov,
                       "en movimiento"),
                      (axs[1], r["energias_rep"], umbral_rep,
                       "en reposo")):
    ax.bar(k, e, color="0.6", width=0.7, label="energía")
    for i, ui in enumerate(u):
        if ui is not None:
            ax.plot([i - 0.4, i + 0.4], [ui, ui], color="black", lw=1.2)
    ax.set_title(tit, fontsize=7.5)
    ax.set_xticks(k)
    ax.set_xticklabels([f"{i}" for i in k])
    ax.set_xlabel("puerta (× 0,75 m)")
    for lado in ("right", "top"):
        ax.spines[lado].set_visible(False)
axs[0].set_ylabel("energía (0–100)")
axs[0].plot([], [], color="black", lw=1.2, label="umbral de fábrica")
axs[0].legend(fontsize=7, frameon=False)
fig.tight_layout()
fig.savefig(tiempos.AQUI / "png/22-puertas.png", dpi=300)
