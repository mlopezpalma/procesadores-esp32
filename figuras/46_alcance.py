"""Figura 46-alcance: alcance relativo al PHY 1M según la diferencia de
sensibilidad típica de la hoja de datos (ESP32-C6 v1.6 y ESP32-S3
v2.2, tablas 6-12 a 6-15), con el modelo log-distancia:
r/r₁ₘ = 10^(ΔS / (10·n)), en espacio libre (n = 2) y con n = 3. Misma
potencia de emisión y mismas antenas.
"""
import matplotlib.pyplot as plt
import numpy as np

import tiempos

SENS = {"ESP32-C6": {"2M": -95.5, "1M": -98.5, "500k": -102.0,
                     "125k": -106.0},
        "ESP32-S3": {"2M": -93.5, "1M": -97.5, "500k": -101.0,
                     "125k": -104.5}}
phys = ["2M", "1M", "500k", "125k"]
fig, ax = plt.subplots(figsize=(4.7, 2.2))
x = np.arange(len(phys))
w = 0.2
k = 0
for chip, s in SENS.items():
    for n, gris in ((2, "0.3"), (3, "0.75")):
        r = [10 ** ((s["1M"] - s[p]) / (10 * n)) for p in phys]
        ax.bar(x + (k - 1.5) * w, r, w, color=gris, ec="black", lw=0.4,
               hatch="" if chip == "ESP32-C6" else "///",
               label=f"{chip}, n = {n}")
        k += 1
ax.axhline(1, color="black", lw=0.5)
ax.set_xticks(x)
ax.set_xticklabels(["2M", "1M", "Coded S=2", "Coded S=8"])
ax.set_ylabel("alcance / alcance en 1M")
ax.legend(fontsize=7, frameon=False, ncol=2, loc="upper left")
ax.set_ylim(0, 3)
ax.set_yticks([0, 0.5, 1, 1.5, 2, 2.5, 3])
ax.set_yticklabels(["0", "0,5", "1", "1,5", "2", "2,5", "3"])
for lado in ("right", "top"):
    ax.spines[lado].set_visible(False)
fig.tight_layout()
fig.savefig(tiempos.AQUI / "png/46-alcance.png", dpi=300)
