"""Figura 65 — Distorsión: recorte duro frente a recorte suave cúbico
(y = 1,5x − 0,5x³ en |x| ≤ 1). Izquierda: curva de transferencia.
Derecha: espectro de un seno de 1 kHz y amplitud 1,5 tras cada uno
(fs = 48 kHz, 4800 muestras, ventana de Hann): el suave concentra la
energía en los primeros armónicos impares. Cálculo con dsp.efectos.
Salida: png/65-recorte.png.
"""
import numpy as np

from _f65 import guarda, limpia, plt
from dsp import efectos

fig, (a1, a2) = plt.subplots(1, 2, figsize=(4.7, 2.3),
                             gridspec_kw={"width_ratios": [1, 1.5]})
x = np.linspace(-2, 2, 401)
a1.plot(x, np.clip(x, -1, 1), color="0.6", lw=1, ls="--",
        label="duro")
a1.plot(x, efectos.recorte_suave(x), color="black", lw=1.1,
        label="suave")
a1.set_xlabel("Entrada")
a1.set_ylabel("Salida")
a1.legend(fontsize=7, frameon=False)
fs, n = 48000, 4800
t = np.arange(n) / fs
s = 1.5 * np.sin(2 * np.pi * 1000 * t)
w = np.hanning(n)
f = np.fft.rfftfreq(n, 1 / fs)
for y, est, c in ((np.clip(s, -1, 1), "--", "0.6"),
                  (efectos.recorte_suave(s), "-", "black")):
    Y = np.abs(np.fft.rfft(y * w))
    a2.plot(f / 1000, 20 * np.log10(Y / Y.max() + 1e-9), ls=est,
            color=c, lw=0.8)
a2.set_xlim(0, 12)
a2.set_ylim(-90, 5)
a2.set_xlabel("Frecuencia (kHz)")
a2.set_ylabel("dB respecto a 1 kHz")
limpia(a1, a2)
guarda(fig, "65-recorte.png")
