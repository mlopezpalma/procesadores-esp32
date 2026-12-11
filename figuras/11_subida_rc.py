"""Figura 11-subida-rc: subida de SDA con varias pull-up y 100 pF.

v(t) = VDD·(1 − e^(−t/RC)). El tiempo de subida de I2C se mide del
30 % al 70 % de VDD (0,8473·RC) y no puede pasar de 1000 ns en modo
estándar ni de 300 ns en modo rápido (NXP UM10204).
"""
import math

import matplotlib.pyplot as plt

import tiempos

VDD, C = 3.3, 100e-12
fig, ax = plt.subplots(figsize=(4.7, 2.4))
ts = [k * 2e-9 for k in range(0, 1001)]
estilos = {1e3: "-", 4.7e3: "--", 10e3: ":"}
for r, ls in estilos.items():
    v = [VDD * (1 - math.exp(-t / (r * C))) for t in ts]
    tr = math.log(0.7 / 0.3) * r * C
    ax.plot([t * 1e9 for t in ts], v, ls, color="black", lw=1.0,
            label=f"{r / 1e3:g} kΩ: tr ≈ {tr * 1e9:.0f} ns"
            .replace(".", ","))
for frac, txt in ((0.3, "0,3·VDD (VIL)"), (0.7, "0,7·VDD (VIH)")):
    ax.axhline(frac * VDD, color="0.55", lw=0.6)
    ax.text(2000, frac * VDD + 0.05, txt, ha="right", fontsize=7,
            color="0.3")
for lim, txt in ((300, "300 ns\nrápido"), (1000, "1000 ns\nestándar")):
    ax.axvline(lim, color="0.55", lw=0.6, ls="-.")
    ax.text(lim + 15, 0.25, txt, fontsize=7, color="0.3")
ax.set_xlim(0, 2000)
ax.set_ylim(0, 3.5)
ax.set_xlabel("tiempo desde que se suelta la línea (ns)")
ax.set_ylabel("tensión de SDA (V)")
ax.legend(loc="lower right", fontsize=7, frameon=False)
for lado in ("right", "top"):
    ax.spines[lado].set_visible(False)
fig.tight_layout()
fig.savefig(tiempos.AQUI / "png/11-subida-rc.png", dpi=300)
