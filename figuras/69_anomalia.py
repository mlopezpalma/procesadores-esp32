"""Figura 69-anomalia: (a) bandas medias de energía de la máquina sana
y de las tres averías simuladas; (b) histograma del error de
reconstrucción del autocodificador int8 con su umbral (percentil 99,5
de la máquina sana en validación).
"""
import json
import sys

import matplotlib.pyplot as plt
import numpy as np

import tiempos
from _mensajes import guardar

sys.path.insert(0, str(tiempos.AQUI.parent / "python"))
from tinyml import datos  # noqa: E402

MOD = tiempos.AQUI.parent / "python" / "tinyml" / "modelos"
info = json.loads((MOD / "vibraciones.json").read_text())
err = np.load(MOD / "vibraciones_errores.npz")
f = (np.arange(datos.BANDAS) * 4 + 2.5) * datos.FS_VIB / datos.MUESTRAS_VIB
estilos = {"sano": ("black", "-"), "desequilibrio": ("0.45", "--"),
           "holgura": ("0.3", ":"), "rodamiento": ("0.6", "-.")}
fig, (a1, a2) = plt.subplots(1, 2, figsize=(4.7, 2.1))
for a, nombre in enumerate(datos.AVERIAS):
    b = datos.bandas(datos.vibraciones(100, semilla=7, averia=a)).mean(0)
    col, ls = estilos[nombre]
    a1.plot(f, b, color=col, ls=ls, lw=0.9, label=nombre)
a1.set_xlabel("frecuencia (Hz)")
a1.set_ylabel("log₁₀ potencia")
a1.legend(fontsize=6.5, frameon=False)
tope = float(np.percentile(np.concatenate([err[n] for n in datos.AVERIAS]), 99.5))
bins = np.linspace(0, tope, 40)
for nombre in datos.AVERIAS:
    col, ls = estilos[nombre]
    a2.hist(np.clip(err[nombre], 0, bins[-1]), bins=bins, histtype="step", color=col, ls=ls,
            lw=0.9, density=True, label=nombre)
a2.axvline(info["umbral"], color="black", lw=0.8)
a2.text(info["umbral"] * 1.05, a2.get_ylim()[1] * 0.85, "umbral", fontsize=7)
a2.set_xlabel("error de reconstrucción")
a2.set_ylabel("densidad")
for a in (a1, a2):
    a.spines[["top", "right"]].set_visible(False)
fig.tight_layout()
guardar(fig, "69-anomalia.png")
