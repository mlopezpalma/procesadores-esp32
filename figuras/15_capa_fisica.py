"""Figura 15-capa-fisica: CANH y CANL, dominante y recesivo.

Valores típicos de la hoja de datos del SN65HVD230 (TI, SLOS346O):
en recesivo, CANH = CANL ≈ 2,3 V; en dominante, CANH ≈ 3 V y
CANL ≈ 1 V (diferencial de 1,5 a 3 V sobre 60 Ω). El receptor da
dominante si la diferencia es ≥ 0,9 V y recesivo si es ≤ 0,5 V.
Los flancos se dibujan con una rampa de 50 ns, solo para que se vean.
"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.ticker import FuncFormatter  # noqa: E402

plt.rcParams.update({"font.size": 7.5, "font.family": "DejaVu Sans",
                     "axes.linewidth": 0.6})
BITS = [1, 1, 0, 1, 0, 0, 1, 1]           # 1 = recesivo, 0 = dominante
TB = 2.0                                  # µs por bit (500 kbit/s)
RAMPA = 0.05
t, h, l = [], [], []
for k, b in enumerate(BITS):
    vh, vl = (2.3, 2.3) if b else (3.0, 1.0)
    t += [k * TB + RAMPA, (k + 1) * TB]
    h += [vh, vh]
    l += [vl, vl]
fig, (a1, a2) = plt.subplots(2, 1, figsize=(4.7, 3.2), sharex=True,
                             gridspec_kw={"height_ratios": [2, 1.2]})
a1.plot(t, h, color="black", lw=1.0, label="CANH")
a1.plot(t, l, color="0.55", lw=1.0, ls="--", label="CANL")
for k, b in enumerate(BITS):
    a1.text(k * TB + TB / 2, 3.45, "R" if b else "D", ha="center",
            fontsize=7)
a1.set_ylim(0.5, 3.7)
a1.set_ylabel("tensión (V)")
a1.legend(loc="lower right", ncol=2, fontsize=7, frameon=False)
a1.set_title("R = recesivo (1), D = dominante (0)", fontsize=7)
d = [a - b for a, b in zip(h, l)]
a2.plot(t, d, color="black", lw=1.0)
a2.axhspan(0.5, 0.9, color="0.88", lw=0)
a2.text(0.1, 0.62, "zona indefinida (0,5-0,9 V)", fontsize=7)
a2.set_ylim(-0.2, 2.4)
a2.set_ylabel("CANH − CANL (V)")
a2.set_xlabel("tiempo (µs)")
coma = FuncFormatter(lambda v, _: f"{v:g}".replace(".", ","))
for a in (a1, a2):
    a.yaxis.set_major_formatter(coma)
    for lado in ("right", "top"):
        a.spines[lado].set_visible(False)
fig.tight_layout()
fig.savefig(Path(__file__).parent / "png" / "15-capa-fisica.png", dpi=300)
