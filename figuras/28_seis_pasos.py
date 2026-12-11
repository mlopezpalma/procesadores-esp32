"""Figura 28.2 — Conmutación en seis pasos: códigos Hall, estado de cada fase (+, − o flotante) y par
resultante en un motor de f.c.e.m. senoidal, frente al par constante del FOC con la misma corriente de pico.
Cálculo de python/control/bldc.py y foc.py. Salida: png/28-seis-pasos.png.
"""
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "python"))
from control import bldc, foc  # noqa: E402
from matplotlib.ticker import FuncFormatter  # noqa: E402

plt.rcParams.update({"font.size": 7.5, "font.family": "DejaVu Sans"})
COMA = FuncFormatter(lambda v, _: f"{v:g}".replace(".", ",").replace("-", "−"))
th = np.linspace(0, 2 * np.pi, 3601)
grados = np.degrees(th)
cod = bldc.hall_desde_angulo(th)
ia, ib, ic = bldc.corrientes_seis_pasos(th, 1.0)
T6 = bldc.par_seis_pasos_senoidal(th, 1.0, 1, 1.0)
a, b, c = foc.fases_senoidales(1.0, th)
Tf = foc.par(a, b, c, th, 1, 1.0)
fig, ejes = plt.subplots(7, 1, figsize=(4.7, 4.9), sharex=True,
                         gridspec_kw={"height_ratios": [1, 1, 1, 1.3, 1.3, 1.3, 2.4]})
for k, nombre in enumerate(("HA", "HB", "HC")):
    ax = ejes[k]
    ax.step(grados, (cod >> (2 - k)) & 1, where="post", color="black", lw=0.9)
    ax.set_ylim(-0.3, 1.3)
    ax.set_yticks([])
    ax.set_ylabel(nombre, rotation=0, ha="right", va="center")
for k, (nombre, i) in enumerate((("fase A", ia), ("fase B", ib), ("fase C", ic))):
    ax = ejes[3 + k]
    ax.step(grados, i, where="post", color="black", lw=0.9)
    ax.fill_between(grados, -1.2, 1.2, where=(i == 0), color="0.88", lw=0, step="post")
    ax.set_ylim(-1.3, 1.3)
    ax.set_yticks([-1, 0, 1])
    ax.set_yticklabels(["−I", "0", "+I"])
    ax.set_ylabel(nombre, rotation=0, ha="right", va="center")
ax = ejes[6]
ax.plot(grados, T6 / Tf.max(), color="black", lw=1.0, label="seis pasos (pico I)")
ax.plot(grados, Tf / Tf.max(), color="0.5", lw=1.0, ls="--", label="FOC (amplitud I)")
ax.set_ylim(0, 1.35)
ax.yaxis.set_major_formatter(COMA)
ax.set_ylabel("par\nrelativo", rotation=0, ha="right", va="center")
ax.legend(frameon=False, fontsize=7, loc="lower right", ncol=2)
for ax in ejes:
    ax.spines[["top", "right"]].set_visible(False)
    for x in range(30, 360, 60):
        ax.axvline(x, color="0.75", lw=0.4, ls=":")
ejes[3].text(362, 1.0, "gris: flota", fontsize=7, va="center")
ejes[-1].set_xticks(range(0, 361, 60))
ejes[-1].set_xlabel("ángulo eléctrico del rotor (grados)")
fig.tight_layout(h_pad=0.2)
salida = Path(__file__).parent / "png" / "28-seis-pasos.png"
fig.savefig(salida, dpi=300)
print(salida)
