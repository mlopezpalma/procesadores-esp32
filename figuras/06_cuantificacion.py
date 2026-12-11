"""Figura 6.1 — Cuantificación de un ADC y error de cuantificación.

Esquema calculado con un ADC ideal de 3 bits (8 niveles) para que se vean los escalones; el ESP32 tiene 12 bits
(4096 niveles) y el mismo error de ±½ LSB. Salida: png/06-cuantificacion.png.
"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

plt.rcParams.update({"font.size": 7.5, "font.family": "DejaVu Sans"})
bits, vfs = 3, 1.0
n = 2**bits
v = np.linspace(0, vfs, 2001)
codigo = np.clip(np.floor(v / vfs * n), 0, n - 1)
reconstruida = (codigo + 0.5) * vfs / n
error = (v - reconstruida) / (vfs / n)
fig, (a1, a2) = plt.subplots(2, 1, figsize=(4.7, 3.4), sharex=True, gridspec_kw={"height_ratios": [2, 1]})
a1.step(v, codigo, where="post", color="black", lw=0.9, label="código de salida")
a1.plot(v, v / vfs * n - 0.5, color="0.5", ls="--", lw=0.8, label="ADC sin cuantificar")
a1.set_ylabel("Código (3 bits)")
a1.set_yticks(range(n))
a1.legend(fontsize=7, frameon=False, loc="upper left")
a1.annotate(r"1 LSB = $V_\mathrm{FS}$ / 2ⁿ", xy=(0.375, 3), xytext=(0.55, 1.2), fontsize=7,
            arrowprops=dict(arrowstyle="->", lw=0.6))
a2.plot(v, error, color="black", lw=0.8)
a2.axhline(0.5, color="0.6", ls=":", lw=0.7)
a2.axhline(-0.5, color="0.6", ls=":", lw=0.7)
a2.set_ylabel("Error (LSB)")
a2.set_ylim(-0.8, 1.6)
a2.set_xlabel("Tensión de entrada (fracción del fondo de escala)")
for a in (a1, a2):
    a.spines[["top", "right"]].set_visible(False)
fig.tight_layout()
salida = Path(__file__).parent / "png" / "06-cuantificacion.png"
fig.savefig(salida, dpi=300)
print(salida)
