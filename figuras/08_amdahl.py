"""Figura 8.3 — Ley de Amdahl: aceleración S(N) = 1 / ((1 − p) + p/N) para varias fracciones paralelas p.

Se dibuja de N = 1 a 16 aunque el ESP32 y el S3 tienen 2 núcleos (el P4 también): así se ve la asíntota 1/(1 − p).
La línea vertical marca N = 2. Fórmula calculada, no medida. Salida: png/08-amdahl.png.
"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

plt.rcParams.update({"font.size": 7.5, "font.family": "DejaVu Sans"})
n = np.linspace(1, 16, 200)
fig, ax = plt.subplots(figsize=(4.7, 2.9))
ax.plot(n, n, color="black", lw=0.8, ls=":", label="ideal (p = 1)")
for p, estilo, gris in ((0.99, "-", "0.0"), (0.95, "-", "0.35"), (0.9, "--", "0.0"), (0.5, "-.", "0.3")):
    s = 1 / ((1 - p) + p / n)
    ax.plot(n, s, color=gris, lw=1.1, ls=estilo, label=f"p = {str(p).replace('.', ',')}")
    s2 = 1 / ((1 - p) + p / 2)
    ax.plot([2], [s2], "o", color="black", ms=3)
ax.axvline(2, color="0.6", lw=0.6)
ax.text(2.2, 14.6, "N = 2 (ESP32, S3)", fontsize=7)
ax.set_xlabel("Núcleos N")
ax.set_ylabel("Aceleración S")
ax.set_xlim(1, 16)
ax.set_ylim(1, 16)
ax.set_xticks([1, 2, 4, 8, 12, 16])
ax.legend(loc="upper left", bbox_to_anchor=(0.02, 0.9), frameon=False, fontsize=7)
ax.spines[["top", "right"]].set_visible(False)
fig.tight_layout()
salida = Path(__file__).parent / "png" / "08-amdahl.png"
fig.savefig(salida, dpi=300)
print(salida)
