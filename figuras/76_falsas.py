"""Figura 75 — Eventos falsos al día frente a la probabilidad de falso positivo por imagen.

Cadena de Markov exacta de vigilancia.presupuesto.tasa_falsas, con 5 análisis por segundo (432 000
al día), para tres reglas: cada imagen (1 de 1), 2 de 3 y 3 de 5. Salida: png/75-falsas.png.
"""
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI.parent / "python"))
from vigilancia.presupuesto import tasa_falsas  # noqa: E402

N_DIA = 86400 * 5
qs = np.logspace(-3, -0.7, 40)
plt.rcParams.update({"font.size": 7.5, "font.family": "DejaVu Sans"})
fig, ax = plt.subplots(figsize=(4.7, 2.6))
for (k, n), estilo, gris in (((1, 1), ":", "0.5"), ((2, 3), "--", "0.3"), ((3, 5), "-", "0")):
    ax.loglog(qs * 100, [tasa_falsas(q, k, n) * N_DIA for q in qs], estilo, color=gris, lw=1.3,
              label=f"{k} de {n}")
ax.axhline(1, color="0.7", lw=0.7)
ax.text(4, 1.5, "uno al día", fontsize=7)
ax.set_xticks([0.1, 1, 10])
ax.set_xticklabels(["0,1", "1", "10"])
ax.axvline(1, color="0.7", lw=0.7)
ax.set_xlabel("falsos positivos por imagen vacía, q (%)")
ax.set_ylabel("eventos falsos al día")
ax.legend(frameon=False, fontsize=7, title="regla", title_fontsize=7)
ax.spines[["top", "right"]].set_visible(False)
fig.tight_layout()
fig.savefig(AQUI / "png" / "76-falsas.png", dpi=300)
print("png/75-falsas.png")
