"""Figura 65 — Curva estática del compresor de 65b (umbral −30 dBFS,
razón 4:1, codo de 6 dB) frente a la identidad, con el detalle del codo
(parábola que empalma valor y pendiente) y la respuesta dinámica a un
salto de 20 dB (ataque 5 ms, relajación 200 ms, fs = 48 kHz).
Cálculo con dsp.efectos. Salida: png/65-compresor.png.
"""
import numpy as np

from _f65 import guarda, limpia, plt
from dsp import efectos

fig, (a1, a2) = plt.subplots(1, 2, figsize=(4.7, 2.4))
x = np.linspace(-60, 0, 601)
a1.plot(x, x, color="0.6", lw=0.8, ls="--", label="sin compresión")
a1.plot(x, efectos.curva_compresor(x, -30, 4, 6), color="black", lw=1.1,
        label="razón 4:1, codo 6 dB")
a1.plot(x, efectos.curva_compresor(x, -30, 4, 0.001), color="black",
        lw=0.6, ls=":", label="codo duro")
a1.axvspan(-33, -27, color="0.9", lw=0)
a1.set_xlabel("Entrada (dBFS)")
a1.set_ylabel("Salida (dBFS)")
a1.set_xlim(-60, 0)
a1.set_ylim(-60, 0)
a1.legend(fontsize=6.8, frameon=False, loc="upper left")
fs = 48000
t = np.arange(int(0.6 * fs)) / fs
amp = np.where((t > 0.1) & (t < 0.35), 0.5, 0.05)
s = amp * np.sin(2 * np.pi * 1000 * t)
y = efectos.compresor(s, -30, 4, 6, 0.005, 0.2, fs)
env = np.abs(y).reshape(-1, 48).max(axis=1)
a2.plot(t[::48] * 1000, 20 * np.log10(amp[::48]), color="0.6", lw=0.8,
        ls="--", label="entrada")
a2.plot(t[::48] * 1000, 20 * np.log10(env + 1e-9), color="black",
        lw=1, label="salida")
a2.set_xlabel("Tiempo (ms)")
a2.set_ylabel("Pico (dBFS)")
a2.set_ylim(-45, 0)
a2.legend(fontsize=6.8, frameon=False, loc="lower center")
limpia(a1, a2)
guarda(fig, "65-compresor.png")
