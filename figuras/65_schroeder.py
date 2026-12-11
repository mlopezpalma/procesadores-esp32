"""Figura 65 — Reverberación de Schroeder (4 peines en paralelo y 2 pasa
todo en serie, retardos de 65b, T60 = 1,5 s, fs = 48 kHz): respuesta al
impulso en dB (gris) y curva de energía restante por integración hacia
atrás (negro), cuya pendiente da el tiempo de reverberación medido.
Cálculo con dsp.efectos. Salida: png/65-schroeder.png.
"""
import numpy as np

from _f65 import guarda, limpia, plt
from dsp import efectos

fs, t60 = 48000, 1.5
d = [1427, 1783, 1973, 2099, 241, 83]
imp = np.zeros(int(2.0 * fs))
imp[0] = 1
h = efectos.schroeder(imp, fs, t60, d)
t = np.arange(len(h)) / fs
e = np.cumsum(h[::-1] ** 2)[::-1]
fig, ax = plt.subplots(figsize=(4.7, 2.3))
ax.plot(t, 20 * np.log10(np.abs(h) / np.abs(h).max() + 1e-9),
        color="0.75", lw=0.3)
ax.plot(t, 10 * np.log10(e / e[0]), color="black", lw=1.1,
        label=f"energía restante; T60 medido = "
              f"{efectos.t60_medido(h, fs):.2f} s".replace(".", ","))
ax.axhline(-60, color="0.5", lw=0.6, ls=":")
ax.set_ylim(-80, 2)
ax.set_xlabel("Tiempo (s)")
ax.set_ylabel("Nivel (dB)")
ax.legend(fontsize=7, frameon=False, loc="upper right")
limpia(ax)
guarda(fig, "65-schroeder.png")
