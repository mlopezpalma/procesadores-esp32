"""Figura 65 — Ponderación A: la expresión analítica de IEC 61672-1:2013
(anexo E) y el filtro digital de tres biquads por transformación
bilineal a 48 kHz que usa el sonómetro de 65f; abajo, el error del
filtro digital en dB, que crece al acercarse a fs/2 = 24 kHz.
Cálculo con dsp.ponderacion. Salida: png/65-ponderacion-a.png.
"""
import numpy as np
from scipy import signal

from _f65 import guarda, limpia, plt
from dsp import ponderacion as P

f = np.logspace(np.log10(10), np.log10(22000), 600)
_, h = signal.sosfreqz(P.sos_ponderacion_a(48000), worN=f, fs=48000)
fig, (a1, a2) = plt.subplots(2, 1, figsize=(4.7, 3.2), sharex=True,
                             gridspec_kw={"height_ratios": [2.2, 1]})
a1.semilogx(f, P.a_analitica(f), color="0.6", lw=2.2,
            label="IEC 61672-1, expresión analítica")
a1.semilogx(f, 20 * np.log10(np.abs(h)), color="black", lw=0.9,
            label="biquads a 48 kHz (bilineal)")
a1.set_ylim(-70, 5)
a1.set_ylabel("Ganancia (dB)")
a1.axhline(0, color="0.8", lw=0.5)
a1.legend(fontsize=7, frameon=False, loc="lower right")
a2.semilogx(f, P.error_digital(48000, f), color="black", lw=0.9)
a2.set_ylim(-6, 1)
a2.set_ylabel("Error (dB)")
a2.set_xlabel("Frecuencia (Hz)")
a2.axhline(0, color="0.8", lw=0.5)
limpia(a1, a2)
guarda(fig, "65-ponderacion-a.png")
