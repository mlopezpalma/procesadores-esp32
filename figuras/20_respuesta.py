"""Figura 20-respuesta: respuesta a un escalón de sensores de primer orden.

y(t) = 1 − exp(−t/τ) con el τ63 % de cada hoja de datos: HR del BME280
1 s (BST-BME280-DS001), HR del SHT31 8 s (SHT3x-DIS), CO₂ del SCD40 60 s
y HR del SCD40 90 s (SCD4x v1.7).
"""
import math

import matplotlib.pyplot as plt

import tiempos

ts = [k * 0.5 for k in range(0, 601)]
fig, ax = plt.subplots(figsize=(4.7, 2.4))
for tau, txt, ls in ((1, "BME280, HR (τ = 1 s)", "-"), (8, "SHT31, HR (τ = 8 s)", "--"),
                     (60, "SCD40, CO₂ (τ = 60 s)", "-."), (90, "SCD40, HR (τ = 90 s)", ":")):
    ax.plot(ts, [100 * (1 - math.exp(-t / tau)) for t in ts], ls, color="black", lw=1.0, label=txt)
for frac, txt in ((63.2, "63 % (t = τ)"), (95, "95 % (t = 3τ)")):
    ax.axhline(frac, color="0.6", lw=0.6)
    ax.text(298, frac - 6, txt, ha="right", fontsize=7, color="0.3")
ax.set_xlim(0, 300)
ax.set_ylim(0, 105)
ax.set_xlabel("tiempo desde el cambio (s)")
ax.set_ylabel("fracción del salto leída (%)")
ax.legend(loc="lower right", bbox_to_anchor=(1.0, 0.12), fontsize=7, frameon=False)
for lado in ("right", "top"):
    ax.spines[lado].set_visible(False)
fig.tight_layout()
fig.savefig(tiempos.AQUI / "png/20-respuesta.png", dpi=300)
