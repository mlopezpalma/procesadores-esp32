"""Figura 12-caudal: caudal útil frente a la frecuencia de reloj, con
el modelo de calculos/cap12.py (bloques de 64 B sin DMA y de 4096 B
con DMA, con un coste fijo supuesto por transacción).
"""
import contextlib
import io
import runpy
from pathlib import Path

import matplotlib.pyplot as plt

import tiempos  # noqa: F401  (estilo común de las figuras)

with contextlib.redirect_stdout(io.StringIO()):
    m = runpy.run_path(str(Path(__file__).resolve().parent.parent
                           / "calculos" / "cap12.py"))

fs = [k * 1e6 for k in range(1, 81)]
x = [f / 1e6 for f in fs]
teor = [m["caudal"](f) / 1e6 for f in fs]
sin = [m["caudal_bloque"](f, m["BLOQUE_CPU"]) / 1e6 for f in fs]
con = [m["caudal_bloque"](f, m["BLOQUE_DMA"]) / 1e6 for f in fs]

fig, ax = plt.subplots(figsize=(4.7, 2.6))
ax.plot(x, teor, color="black", lw=1.0, label="teórico (f/8)")
ax.plot(x, con, color="0.35", lw=1.2, ls="--",
        label="con DMA, bloques de 4096 B")
ax.plot(x, sin, color="0.55", lw=1.2, ls=":",
        label="sin DMA, bloques de 64 B")
ax.set_xlabel("frecuencia de SCLK (MHz)")
ax.set_ylabel("caudal útil (MB/s)")
ax.set_xlim(0, 80)
ax.set_ylim(0, 10.5)
ax.grid(color="0.85", lw=0.5)
ax.legend(frameon=False, fontsize=7)
ax.text(78, 0.6, "coste fijo supuesto: 5 µs por transacción",
        ha="right", fontsize=7, color="0.3")
fig.tight_layout()
fig.savefig(Path(__file__).resolve().parent / "png" / "12-caudal.png",
            dpi=300)
