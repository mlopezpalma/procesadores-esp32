"""Figura 39-alcance: pérdida de trayecto frente a la distancia.

Pérdidas en espacio libre (exponente 2) y con exponente 3 (interior
típico, hipótesis) a 2437 MHz, desde 40,2 dB a 1 m. Líneas
horizontales: presupuesto de enlace del ESP32 (hoja de datos v5.3):
802.11b a 1 Mbit/s (19,5 dBm, −98 dBm) y 802.11n MCS7 HT20 (13 dBm,
−73 dBm), con antenas de 0 dBi y sin margen.
"""
import math
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

plt.rcParams.update({"font.size": 7.5, "font.family": "DejaVu Sans"})
lam = 299_792_458 / 2437e6
p1 = 20 * math.log10(4 * math.pi / lam)
ds = [10 ** (k / 50) for k in range(0, 201)]          # 1 m a 10 km
fig, ax = plt.subplots(figsize=(4.7, 2.6))
for n, ls, txt in ((2, "-", "espacio libre (n = 2)"),
                   (3, "--", "interior (n = 3, supuesto)")):
    ax.plot(ds, [p1 + 10 * n * math.log10(d) for d in ds], ls,
            color="black", lw=1, label=txt)
for pres, txt in ((117.5, "802.11b 1 Mbit/s: 117,5 dB"),
                  (86.0, "MCS7 HT20: 86 dB")):
    ax.axhline(pres, color="0.5", lw=0.7, ls=":")
    ax.text(1.1, pres + 1.5, txt, fontsize=7, color="0.25")
ax.set_xscale("log")
ax.set_xlim(1, 1e4)
ax.set_ylim(35, 140)
ax.set_xlabel("distancia (m)")
ax.set_ylabel("pérdida de trayecto (dB)")
ax.legend(loc="lower right", fontsize=7, frameon=False)
for lado in ("right", "top"):
    ax.spines[lado].set_visible(False)
fig.tight_layout()
salida = Path(__file__).parent / "png" / "39-alcance.png"
fig.savefig(salida, dpi=300)
print(salida)
