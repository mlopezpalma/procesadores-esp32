"""Figura 61-anomalias: tres horas de temperatura de una placa cada
10 s (datos sintéticos, los mismos que usan las pruebas) con un pico
falso. Arriba, la serie, la mediana móvil y la muestra que marca
analisis.anomalias(); abajo, cuántas «MAD» se aleja cada muestra.
"""
import sys

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

import tiempos
from _mensajes import guardar

sys.path.insert(0, str(tiempos.AQUI.parent / "python"))
from series import analisis  # noqa: E402

rng = np.random.default_rng(61)
t = pd.date_range("2026-12-01", periods=1080, freq="10s", tz="UTC")
v = 21 + 1.5 * np.sin(np.arange(1080) / 200) + rng.normal(0, .05, 1080)
v[500] += 4.0
s = pd.Series(v, index=t)
a = analisis.anomalias(s)
med = s.rolling(30, center=True, min_periods=5).median()
mad = (s - med).abs().rolling(30, center=True, min_periods=5).median()
z = (s - med).abs() / (1.4826 * mad)
h = (t - t[0]).total_seconds() / 3600
fig, (a1, a2) = plt.subplots(2, 1, figsize=(4.7, 2.8), sharex=True)
a1.plot(h, s, color="0.6", lw=0.6, label="medida")
a1.plot(h, med, color="black", lw=0.9, label="mediana móvil")
a1.plot(h[a.values], s[a].values, "o", mfc="white", mec="black",
        ms=5, label="anomalía")
a1.set_ylabel("°C")
a1.legend(fontsize=7, frameon=False, loc="upper right")
a2.semilogy(h, z.clip(lower=0.01), color="black", lw=0.5)
a2.axhline(5, color="0.4", ls="--", lw=0.8)
a2.text(0.02, 7, "umbral: 5", fontsize=7)
a2.set_ylabel("|x − mediana| / σ")
a2.set_xlabel("horas")
for ax in (a1, a2):
    ax.grid(True, color="0.88", lw=0.5)
guardar(fig, "61-anomalias.png")
