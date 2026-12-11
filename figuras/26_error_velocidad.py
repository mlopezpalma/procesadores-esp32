"""Figura 26.2 — Error relativo de la velocidad medida por diferencia y por periodo.

Encoder de 1320 cuentas por vuelta de salida (330 flancos de subida de A). Diferencia con
ventana de 1 ms y de 10 ms: error = una cuenta / ventana. Periodo: error = incertidumbre del
instante (1 µs y 5 µs, hipótesis) / tiempo entre flancos. Salida: png/26-error-velocidad.png.
"""
import math
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

plt.rcParams.update({"font.size": 7.5, "font.family": "DejaVu Sans"})
CPR, FA = 1320, 330
w = np.logspace(-1, math.log10(20), 300)        # rad/s de salida
fig, ax = plt.subplots(figsize=(4.7, 2.7))
for ventana, estilo in ((1e-3, "-"), (10e-3, "--")):
    err = 2 * math.pi / (CPR * ventana) / w * 100
    ax.loglog(w, err, color="black", ls=estilo, lw=1.0,
              label=f"diferencia, ventana {ventana * 1e3:.0f} ms")
for dtj, gris in ((1e-6, "0.35"), (5e-6, "0.6")):
    err = dtj * FA * w / (2 * math.pi) * 100
    ax.loglog(w, err, color=gris, lw=1.2, label=f"periodo, incertidumbre {dtj * 1e6:.0f} µs")
ax.set_xlabel("Velocidad del eje de salida (rad/s)")
ax.set_ylabel("Error relativo (%)")
ax.set_ylim(1e-3, 1e4)
ax.legend(fontsize=7, frameon=False, loc="upper right")
ax.spines[["top", "right"]].set_visible(False)
fig.tight_layout()
salida = Path(__file__).parent / "png" / "26-error-velocidad.png"
fig.savefig(salida, dpi=300)
print(salida)
