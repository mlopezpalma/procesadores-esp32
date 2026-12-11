"""Figura 27.3 — Rampa trapezoidal y rampa en S para una vuelta (3200 micropasos), 3200 micropasos/s y
6400 micropasos/s²; la rampa en S sube la aceleración en 0,1 s. Cálculo de python/control/paso_a_paso.py.
Salida: png/27-rampas.png.
"""
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "python"))
from control import paso_a_paso as pp  # noqa: E402

plt.rcParams.update({"font.size": 7.5, "font.family": "DejaVu Sans"})
from matplotlib.ticker import FuncFormatter  # noqa: E402
COMA = FuncFormatter(lambda v, _: f"{v:g}".replace(".", ",").replace("-", "−"))
D, V, A, TJ = 3200, 3200, 6400, 0.1
t1, x1, v1 = pp.rampa_trapezoidal(D, V, A, dt=1e-3)
a1 = np.gradient(v1, t1)
t2, x2, v2, a2 = pp.rampa_s(D, V, A, TJ, dt=1e-3)
fig, ejes = plt.subplots(3, 1, figsize=(4.7, 3.9), sharex=True)
for ax, y1, y2, nombre in zip(ejes, (x1, v1, a1), (x2, v2, a2),
                              ("posición\n(micropasos)", "velocidad\n(micropasos/s)", "aceleración\n(micropasos/s²)")):
    ax.plot(t1, y1, color="black", lw=1.0, label="trapezoidal")
    ax.plot(t2, y2, color="0.5", lw=1.2, ls="--", label="en S (t(j) = 0,1 s)")
    ax.set_ylabel(nombre)
    ax.spines[["top", "right"]].set_visible(False)
ejes[2].set_ylim(-8000, 8000)
ejes[0].legend(frameon=False, fontsize=7, loc="lower right")
ejes[2].set_xlabel("tiempo (s)")
for _ax in fig.axes:
    _ax.yaxis.set_major_formatter(COMA)
    _ax.xaxis.set_major_formatter(COMA)
fig.tight_layout()
salida = Path(__file__).parent / "png" / "27-rampas.png"
fig.savefig(salida, dpi=300)
print(salida)
