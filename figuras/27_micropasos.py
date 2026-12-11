"""Figura 27.1 — Corrientes de fase en paso completo, medio paso y 1/16 de paso.

Las corrientes salen de python/control/paso_a_paso.py (corrientes_micropaso), las mismas que usa la
simulación del capítulo. Abajo, el ángulo de equilibrio del rotor que resulta en cada caso.
Salida: png/27-micropasos.png.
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
fig, ejes = plt.subplots(3, 1, figsize=(4.7, 4.2), sharex=True)
for ax, m, titulo in zip(ejes, (1, 2, 16), ("paso completo (dos fases)", "medio paso", "1/16 de paso")):
    pasos = 4                                  # cuatro pasos completos = una vuelta eléctrica
    k = np.arange(pasos * m + 1)
    ia, ib = pp.corrientes_micropaso(k, m)
    x = k / m                                  # en pasos completos
    ax.step(x, ia, where="post", color="black", lw=1.0, label="fase A")
    ax.step(x, ib, where="post", color="0.55", lw=1.0, ls="--", label="fase B")
    ax.axhline(0, color="0.8", lw=0.5)
    ax.set_ylim(-1.15, 1.15)
    ax.set_yticks([-1, -0.71, 0, 0.71, 1])
    ax.set_yticklabels(["−1", "−0,71", "0", "0,71", "1"])
    ax.set_ylabel("I / I(pico)")
    ax.set_title(titulo, fontsize=7.5, loc="left")
    ax.spines[["top", "right"]].set_visible(False)
ejes[0].legend(loc="upper right", fontsize=7, frameon=False, ncol=2)
ejes[-1].set_xlabel("posición pedida (pasos completos de 1,8°)")
for _ax in fig.axes:
    pass
fig.tight_layout()
salida = Path(__file__).parent / "png" / "27-micropasos.png"
fig.savefig(salida, dpi=300)
print(salida)
