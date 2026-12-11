"""Figura 28.4 — Hexágono de la SVPWM con bus de 12 V: los seis vectores activos (módulo 2/3·Vbus = 8 V),
el círculo que alcanza el PWM senoidal (Vbus/2 = 6 V) y el que alcanza la SVPWM (Vbus/√3 ≈ 6,93 V).
A la derecha, la tensión de una fase con inyección de secuencia cero (forma de «silla»).
Cálculo de python/control/foc.py. Salida: png/28-svpwm.png.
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
VB = 12.0
fig, (ax, ax2) = plt.subplots(1, 2, figsize=(4.7, 2.5), gridspec_kw={"width_ratios": [1, 1.25]})
vs = foc.vectores_base(VB)
hx = [v[0] for v in vs] + [vs[0][0]]
hy = [v[1] for v in vs] + [vs[0][1]]
ax.plot(hx, hy, color="black", lw=0.9)
estados = ["100", "110", "010", "011", "001", "101"]
for (x, y), e in zip(vs, estados):
    ax.annotate("", (x, y), (0, 0), arrowprops=dict(arrowstyle="->", lw=0.7, color="0.3"))
    ax.text(x * 1.2, y * 1.2, e, ha="center", va="center", fontsize=7)
t = np.linspace(0, 2 * np.pi, 400)
for rad, est, nom in ((VB / 2, "--", "senoidal"), (VB / np.sqrt(3), "-", "SVPWM")):
    ax.plot(rad * np.cos(t), rad * np.sin(t), color="0.5", ls=est, lw=0.8, label=nom)
ax.set_aspect("equal")
ax.set_xlim(-11.5, 11.5)
ax.set_ylim(-10.5, 10.5)
ax.set_xlabel("α (V)")
ax.set_ylabel("β (V)")
ax.legend(frameon=False, fontsize=7, loc="lower center", bbox_to_anchor=(0.5, 1.0), ncol=2)
th = np.linspace(0, 2 * np.pi, 721)
amp = VB / np.sqrt(3)
a, b, c = foc.fases_senoidales(amp, th)
sa, sb, sc = foc.svpwm(a, b, c, VB)
ax2.plot(np.degrees(th), sa, color="black", lw=1.0, label="fase A con SVPWM")
ax2.plot(np.degrees(th), a + VB / 2, color="0.5", lw=0.9, ls="--", label="senoidal (recorta)")
ax2.axhline(VB, color="0.7", lw=0.5)
ax2.axhline(0, color="0.7", lw=0.5)
ax2.set_xticks(range(0, 361, 90))
ax2.set_xlabel("ángulo eléctrico (grados)")
ax2.set_ylabel("tensión de fase (V)")
ax2.legend(frameon=False, fontsize=7, loc="upper right")
ax2.set_ylim(-1.5, 15.5)
for a_ in (ax, ax2):
    a_.spines[["top", "right"]].set_visible(False)
    a_.xaxis.set_major_formatter(COMA)
    a_.yaxis.set_major_formatter(COMA)
fig.tight_layout()
salida = Path(__file__).parent / "png" / "28-svpwm.png"
fig.savefig(salida, dpi=300)
print(salida)
