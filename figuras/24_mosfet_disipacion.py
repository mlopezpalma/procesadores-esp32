"""Figura 24.3 — Temperatura de la unión del AO3400A frente a la corriente, según la tensión de puerta.

Hoja de datos AO3400A (Alpha & Omega, rev. 3.1): RDS(on) máx. 26,5 mΩ (VGS = 10 V), 32 mΩ (4,5 V), 48 mΩ (2,5 V);
RθJA = 125 °C/W (régimen permanente, máx.); TJ máx. = 150 °C. Ambiente de 40 °C (hipótesis), conducción continua
(ciclo del 100 %) y RDS(on) a 25 °C (sin el aumento en caliente). Salida: png/24-mosfet-disipacion.png.
"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

plt.rcParams.update({"font.size": 7.5, "font.family": "DejaVu Sans"})
I = np.linspace(0, 5, 200)
fig, ax = plt.subplots(figsize=(4.7, 2.6))
for vgs, rds, estilo in (("2,5 V (cota para 3,3 V)", 0.048, "-"), ("4,5 V", 0.032, "--"), ("10 V", 0.0265, ":")):
    ax.plot(I, 40 + I**2 * rds * 125, color="black", ls=estilo, lw=1.0, label=f"VGS = {vgs}")
ax.axhline(150, color="0.5", lw=0.8)
ax.text(0.1, 153, "TJ máx. = 150 °C", fontsize=7)
ax.set_xlabel("Corriente de drenador continua (A)")
ax.set_ylabel("TJ estimada (°C)")
ax.set_ylim(30, 200)
ax.legend(frameon=False, fontsize=7)
ax.spines[["top", "right"]].set_visible(False)
fig.tight_layout()
salida = Path(__file__).parent / "png" / "24-mosfet-disipacion.png"
fig.savefig(salida, dpi=300)
print(salida)
