"""Figura 27.4 — Resonancia: rizado de la velocidad del rotor frente a la velocidad pedida, en paso
completo, medio paso y 1/16, con una carga de inercia igual a la del rotor (ζ = 0,05, hipótesis).
Las cruces marcan las velocidades en las que la simulación pierde pasos. Simulación de
python/control/paso_a_paso.py (simular_pasos, 0,3 s por punto). Salida: png/27-resonancia.png.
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
M = pp.MOTOR_EJEMPLO
fn = pp.frecuencia_natural(M, M.J)
fs = np.arange(40, 620, 20)
fig, ax = plt.subplots(figsize=(4.7, 2.7))
for m, estilo, gris in ((1, "-", "black"), (2, "--", "0.45"), (16, ":", "black")):
    riz, perd = [], []
    for f in fs:
        s = pp.simular_pasos(M, f, m, 0.3, J_carga=M.J)
        riz.append(pp.rizado_velocidad(s, f, 0.1))
        perd.append(pp.pasos_perdidos(s) != 0)
    riz = np.array(riz)
    nombre = {1: "paso completo", 2: "medio paso", 16: "1/16"}[m]
    ax.semilogy(fs, np.maximum(riz, 1e-3), ls=estilo, color=gris, lw=1.1, label=nombre)
    p = np.array(perd)
    if p.any():
        ax.plot(fs[p], np.maximum(riz[p], 1e-3), "x", color="black", ms=5)
ax.axvline(fn, color="0.6", lw=0.7)
ax.text(fn + 6, 20, f"f(n) ≈ {fn:.0f} Hz".replace(".", ","), fontsize=7)
ax.set_xlabel("velocidad pedida (pasos completos/s)")
ax.set_ylabel("rizado de la velocidad\n(desv. típica / media)")
ax.legend(frameon=False, fontsize=7, loc="upper right")
ax.spines[["top", "right"]].set_visible(False)
for _ax in fig.axes:
    pass
fig.tight_layout()
salida = Path(__file__).parent / "png" / "27-resonancia.png"
fig.savefig(salida, dpi=300)
print(salida)
