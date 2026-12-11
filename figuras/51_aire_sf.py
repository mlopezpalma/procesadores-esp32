"""Figura 51-aire-sf: tiempo en el aire frente al factor de dispersión.

Fórmula del SX1276 (hoja de datos, 4.1.1.7) en python/lora/aire.py: BW 125 kHz,
CR 4/5, preámbulo de 8 símbolos, cabecera explícita, CRC y optimización de baja
tasa a partir de SF11. Cada SF más duplica la duración del símbolo; el salto de
SF10 a SF11 es menor porque la optimización empaqueta menos bits por símbolo.
"""
import sys
from pathlib import Path

import matplotlib.pyplot as plt

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "python"))
from lora.aire import tiempo_en_aire_sx127x  # noqa: E402

from _mensajes import guardar  # noqa: E402

sfs = list(range(7, 13))
fig, ax = plt.subplots(figsize=(4.7, 2.7))
for pl, est, m in ((10, "-", "o"), (20, "--", "s"), (50, ":", "^")):
    ax.plot(sfs, [tiempo_en_aire_sx127x(pl, s, 125e3) * 1e3 for s in sfs], est,
            marker=m, ms=3.5, color="black", lw=1, label=f"{pl} B")
ax.set_yscale("log")
ax.set_xlabel("factor de dispersión (SF)", fontsize=7)
ax.set_ylabel("tiempo en el aire (ms)", fontsize=7)
ax.set_xticks(sfs)
ax.tick_params(labelsize=7)
ax.grid(True, which="both", color="0.88", lw=0.5)
ax.legend(title="carga útil", fontsize=7, title_fontsize=7, frameon=False)
for lado in ("right", "top"):
    ax.spines[lado].set_visible(False)
fig.tight_layout()
guardar(fig, "51-aire-sf.png")
