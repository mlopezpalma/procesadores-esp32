"""Figura 23-relatividad: adelanto del reloj del satélite en un día.

Mismas constantes e hipótesis que calculos/cap23.py (IS-GPS-200:
μ = 3,986005·10¹⁴ m³/s²; órbita circular de medio día sidéreo; radio
WGS-84). Especial: −v²/2c²; general: μ/c²·(1/R − 1/a).
"""
import math

import matplotlib.pyplot as plt

import tiempos

C, MU, R = 299_792_458.0, 3.986005e14, 6_378_137.0
T = 86_164.0905 / 2
a = (MU * T**2 / (4 * math.pi**2)) ** (1 / 3)
esp = -MU / a / (2 * C**2)
gen = MU / C**2 * (1 / R - 1 / a)
horas = [h / 4 for h in range(0, 97)]
fig, ax = plt.subplots(figsize=(4.7, 2.5))
for k, ls, txt in ((gen, "--", "relatividad general (gravedad)"),
                   (esp, ":", "relatividad especial (velocidad)"),
                   (gen + esp, "-", "total")):
    ax.plot(horas, [k * h * 3600 * 1e6 for h in horas], ls, color="black",
            lw=1.1, label=txt)
ax.axhline(0, color="0.6", lw=0.5)
tot = (gen + esp) * 86400
ax.text(24, tot * 1e6 + 2, f"{tot * 1e6:.1f} µs ≈ {tot * C / 1e3:.1f} km".replace(".", ","),
        ha="right", fontsize=7)
ax.set_xlim(0, 24)
ax.set_xticks(range(0, 25, 4))
ax.set_xlabel("horas")
ax.set_ylabel("adelanto del reloj (µs)")
ax.legend(loc="upper left", fontsize=7, frameon=False)
for lado in ("right", "top"):
    ax.spines[lado].set_visible(False)
fig.tight_layout()
fig.savefig(tiempos.AQUI / "png/23-relatividad.png", dpi=300)
