"""Figura 47-autonomia: autonomía del sensor dormido 47a frente al periodo.

Mismo modelo y mismas hipótesis que cap47.py (se importa de allí): fases de
arranque, escucha de la red y transmisión; deep sleep más regulador; batería
de 1000 mAh al 80 %. Dos chips (H2 y C6) y dos tiempos de escucha (1 s y 5 s).
Las curvas de trazos incluyen la autodescarga del 2 % al mes.
"""
import importlib.util
import io
import contextlib
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

RAIZ = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location("cap47", RAIZ / "calculos" / "cap47.py")
cap47 = importlib.util.module_from_spec(spec)
with contextlib.redirect_stdout(io.StringIO()):
    spec.loader.exec_module(cap47)

plt.rcParams.update({"font.size": 7.5, "font.family": "DejaVu Sans"})
fig, ax = plt.subplots(figsize=(4.7, 2.8))
periodos = np.logspace(np.log10(30), np.log10(3 * 3600), 200)
for chip, t_red, estilo, nombre in (("h2", 1.0, ("black", "-"), "H2, escucha 1 s"),
                                    ("h2", 5.0, ("black", "-."), "H2, escucha 5 s"),
                                    ("c6", 1.0, ("0.5", "-"), "C6, escucha 1 s")):
    dias = [cap47.CAP * cap47.UTIL / cap47.corriente_media(chip, t_red, p) / 24 for p in periodos]
    dias_a = [cap47.CAP * cap47.UTIL / (cap47.corriente_media(chip, t_red, p) + cap47.I_AUTO) / 24
              for p in periodos]
    ax.plot(periodos / 60, dias, color=estilo[0], ls=estilo[1], lw=1.2, label=nombre)
    if chip == "h2" and t_red == 1.0:
        ax.plot(periodos / 60, dias_a, color="black", ls="--", lw=0.9, label="H2, 1 s, con autodescarga")
ax.set_xscale("log")
ax.set_yscale("log")
ax.set_xlabel("periodo entre medidas (min)")
ax.set_ylabel("autonomía (días)")
ax.grid(True, which="both", color="0.85", lw=0.4)
ax.legend(fontsize=7, frameon=False, loc="upper left")
fig.tight_layout()
salida = Path(__file__).parent / "png" / "47-autonomia.png"
fig.savefig(salida, dpi=300)
print(salida)
