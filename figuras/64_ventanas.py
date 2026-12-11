"""Figura 64 — Ventanas rectangular, Hann, Hamming y Blackman: forma
(izquierda) y espectro de un tono que cae entre dos cajones (derecha),
donde se ven el lóbulo principal y las fugas. 64 muestras, tono en el
cajón 10,5; FFT con cero-relleno a 4096 para ver la forma continua.
Cálculo, no medida. Salida: png/64-ventanas.png.
"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from scipy.signal import windows

plt.rcParams.update({"font.size": 7.5, "font.family": "DejaVu Sans"})
M = 64
vs = [("rectangular", np.ones(M), "-", "0.6"),
      ("Hann", windows.hann(M, False), "-", "black"),
      ("Hamming", windows.hamming(M, False), "--", "black"),
      ("Blackman", windows.blackman(M, False), ":", "black")]
fig, (a1, a2) = plt.subplots(1, 2, figsize=(4.7, 2.4),
                             gridspec_kw={"width_ratios": [1, 1.6]})
k = np.arange(M)
x = np.cos(2 * np.pi * 10.5 * k / M)
for nom, w, ls, c in vs:
    a1.plot(k, w, ls=ls, color=c, lw=1)
    X = np.abs(np.fft.rfft(x * w, 4096))
    X /= X.max()
    f = np.arange(len(X)) * M / 4096
    a2.plot(f, 20 * np.log10(X + 1e-12), ls=ls, color=c, lw=0.9,
            label=nom)
a1.set_xlabel("Muestra")
a1.set_ylabel("w[k]")
a1.spines[["top", "right"]].set_visible(False)
a2.set_xlim(0, 32)
a2.set_ylim(-100, 5)
a2.set_xlabel("Cajón de la FFT (tono en 10,5)")
a2.set_ylabel("dB")
a2.legend(fontsize=7, frameon=False, loc="upper right")
a2.spines[["top", "right"]].set_visible(False)
fig.tight_layout()
salida = Path(__file__).parent / "png" / "64-ventanas.png"
fig.savefig(salida, dpi=300)
print(salida)
