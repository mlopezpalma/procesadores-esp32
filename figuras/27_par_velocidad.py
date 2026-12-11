"""Figura 27.2 — Curva par–velocidad calculada para el motor de ejemplo con 12 V y 24 V de bus.

Modelo de python/control/paso_a_paso.py: fase R–L con f.c.e.m., fundamental 4V/π, corriente limitada a I_n
y micropasos senoidales (par máximo T_h/√2). Motor de ejemplo (hipótesis): 1,7 A, 1,5 Ω, 2,8 mH, 0,40 N·m.
Salida: png/27-par-velocidad.png.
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
f = np.linspace(1, 6000, 600)
fig, ax = plt.subplots(figsize=(4.7, 2.6))
for V, estilo in ((12, "-"), (24, "--")):
    T = pp.par_velocidad(M, V, f)
    ax.plot(f, T, color="black", ls=estilo, lw=1.1, label=f"bus de {V} V")
    fc = pp.velocidad_esquina(M, V)
    ax.plot([fc], [M.T_micro], "o", color="black", ms=3)
    ax.annotate(f"esquina ≈ {fc:.0f} pasos/s".replace(".", ","), (fc, M.T_micro),
                xytext=(fc - 1400 if V == 12 else fc + 150, M.T_micro + 0.03), fontsize=7)
ax.axhline(M.T_h, color="0.6", lw=0.6, ls=":")
ax.text(4300, M.T_h + 0.008, "par de retención (dos fases)", fontsize=7, color="0.3")
ax.set_xlabel("velocidad (pasos completos/s); 1000 pasos/s = 300 rpm")
ax.set_ylabel("par máximo (N·m)")
ax.set_ylim(0, 0.47)
ax.set_xlim(0, 6000)
ax.legend(frameon=False, fontsize=7, loc="lower left")
ax.spines[["top", "right"]].set_visible(False)
for _ax in fig.axes:
    _ax.yaxis.set_major_formatter(COMA)
    _ax.xaxis.set_major_formatter(COMA)
fig.tight_layout()
salida = Path(__file__).parent / "png" / "27-par-velocidad.png"
fig.savefig(salida, dpi=300)
print(salida)
