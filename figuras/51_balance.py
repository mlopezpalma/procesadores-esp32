"""Figura 51-balance: potencia recibida frente a distancia a 869,525 MHz.

Hipótesis de calculos/cap51.py: 14 dBm, antenas de 2 dBi, 1 dB de cables.
Tres modelos de pérdidas: espacio libre (n = 2) y log-distancia con n = 2,7 y
n = 3,5 desde 1 m. Sensibilidades del SX1276 a BW 125 kHz (tabla 10): SF7,
SF9 y SF12, con el margen de 10 dB dibujado encima.
"""
import math
import sys
from pathlib import Path

import matplotlib.pyplot as plt

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "python"))
from lora.aire import SENSIBILIDAD_SX1276_DBM, perdidas_espacio_libre_db  # noqa: E402

from _mensajes import guardar  # noqa: E402

F, PIRE = 869.525e6, 14 + 2 + 2 - 1
L1 = perdidas_espacio_libre_db(1, F)
d = [10 ** (k / 40) for k in range(80, 241)]       # 100 m … 1000 km
fig, ax = plt.subplots(figsize=(4.7, 2.9))
for n, est, txt in ((2, "-", "espacio libre"), (2.7, "--", "n = 2,7"), (3.5, "-.", "n = 3,5")):
    ax.plot([x / 1000 for x in d], [PIRE - L1 - 10 * n * math.log10(x) for x in d], est,
            color="black", lw=1, label=txt)
for sf in (7, 9, 12):
    s = SENSIBILIDAD_SX1276_DBM[125][sf]
    ax.axhline(s, color="0.55", lw=0.6, ls=":")
    ax.axhline(s + 10, color="0.8", lw=0.6)
    ax.text(0.11, s + 0.8, f"SF{sf}: {s} dBm".replace("-", "−"), fontsize=7, color="0.3")
ax.set_xscale("log")
ax.set_xlim(0.1, 1000)
ax.set_ylim(-150, -40)
ax.set_xlabel("distancia (km)", fontsize=7)
ax.set_ylabel("potencia recibida (dBm)", fontsize=7)
ax.tick_params(labelsize=7)
ax.legend(fontsize=7, frameon=False, loc="upper right")
for lado in ("right", "top"):
    ax.spines[lado].set_visible(False)
fig.tight_layout()
guardar(fig, "51-balance.png")
