"""Figura 28.3 — De tres corrientes de fase senoidales a (α, β) con Clarke y a (d, q) con Park.
Corriente de pico 1 A, toda en el eje q. Cálculo de python/control/foc.py. Salida: png/28-clarke-park.png.
"""
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "python"))
from control import foc  # noqa: E402
from matplotlib.ticker import FuncFormatter  # noqa: E402

plt.rcParams.update({"font.size": 7.5, "font.family": "DejaVu Sans"})
COMA = FuncFormatter(lambda v, _: f"{v:g}".replace(".", ",").replace("-", "−"))
th = np.linspace(0, 4 * np.pi, 1601)
g = np.degrees(th)
a, b, c = foc.fases_senoidales(1.0, th)
al, be = foc.clarke(a, b, c)
d, q = foc.park(al, be, th)
fig, ejes = plt.subplots(3, 1, figsize=(4.7, 3.6), sharex=True)
for y, est, nom in ((a, "-", "a"), (b, "--", "b"), (c, ":", "c")):
    ejes[0].plot(g, y, color="black", ls=est, lw=0.9, label=nom)
ejes[0].set_ylabel("fases (A)")
ejes[1].plot(g, al, color="black", lw=0.9, label="α")
ejes[1].plot(g, be, color="0.5", lw=0.9, ls="--", label="β")
ejes[1].set_ylabel("Clarke (A)")
ejes[2].plot(g, q, color="black", lw=1.1, label="q")
ejes[2].plot(g, d, color="0.5", lw=1.1, ls="--", label="d")
ejes[2].set_ylabel("Park (A)")
for ax in ejes:
    ax.set_ylim(-1.3, 1.3)
    ax.yaxis.set_major_formatter(COMA)
    ax.legend(frameon=False, fontsize=7, loc="upper right", ncol=3)
    ax.spines[["top", "right"]].set_visible(False)
ejes[-1].set_xticks(range(0, 721, 90))
ejes[-1].set_xlabel("ángulo eléctrico θ (grados)")
fig.tight_layout()
salida = Path(__file__).parent / "png" / "28-clarke-park.png"
fig.savefig(salida, dpi=300)
print(salida)
