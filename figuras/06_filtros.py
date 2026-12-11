"""Figura 6.2 — Media móvil de 16 puntos y filtro exponencial con α = 1/16 ante un escalón con ruido.

Simulación (no medida): muestreo a 1 kHz, escalón de 1000 a 3000 cuentas en t = 100 ms y ruido gaussiano de
desviación 60 cuentas (semilla fija). Los filtros son los mismos que en 06b-filtros-adc. Salida: png/06-filtros.png.
"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

plt.rcParams.update({"font.size": 7.5, "font.family": "DejaVu Sans"})
rng = np.random.default_rng(6)
n = 300
t = np.arange(n)                      # ms
x = np.where(t >= 100, 3000, 1000) + rng.normal(0, 60, n)
media = np.convolve(x, np.ones(16) / 16, mode="full")[:n]
media[:15] = np.nan
exp = np.empty(n)
exp[0] = x[0]
for i in range(1, n):
    exp[i] = exp[i - 1] + (x[i] - exp[i - 1]) / 16
fig, ax = plt.subplots(figsize=(4.7, 2.7))
ax.plot(t, x, color="0.75", lw=0.6, label="bruto (ruido σ = 60)")
ax.plot(t, media, color="black", lw=1.0, label="media móvil, N = 16")
ax.plot(t, exp, color="black", lw=1.0, ls="--", label="exponencial, α = 1/16")
ax.set_xlabel("Tiempo (ms), 1 muestra por ms")
ax.set_ylabel("Cuentas del ADC")
ax.set_xlim(50, 250)
ax.legend(fontsize=7, frameon=False, loc="lower right")
ax.spines[["top", "right"]].set_visible(False)
fig.tight_layout()
salida = Path(__file__).parent / "png" / "06-filtros.png"
fig.savefig(salida, dpi=300)
print(salida)
