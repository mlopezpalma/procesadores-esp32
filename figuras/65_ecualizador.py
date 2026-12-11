"""Figura 65 — Ecualizador gráfico de 10 bandas de una octava (biquads
peaking del Audio EQ Cookbook, Q = 1,414, fs = 48 kHz): respuesta de
cada banda (gris) y del conjunto (negro) con las ganancias
+6, +4, 0, −3, −6, 0, +3, +6, 0, −4 dB. El total no es la suma exacta
de las curvas en dB porque las bandas vecinas se solapan.
Cálculo con dsp.diseno. Salida: png/65-ecualizador.png.
"""
import numpy as np
from scipy import signal

from _f65 import guarda, limpia, plt
from dsp import diseno

g = [6, 4, 0, -3, -6, 0, 3, 6, 0, -4]
fs = 48000
eq = diseno.ecualizador(g, fs)
f = np.logspace(np.log10(15), np.log10(22000), 800)
fig, ax = plt.subplots(figsize=(4.7, 2.5))
for fila in eq:
    _, h = signal.sosfreqz(fila[None, :], worN=f, fs=fs)
    ax.semilogx(f, 20 * np.log10(np.abs(h)), color="0.65", lw=0.7)
_, h = signal.sosfreqz(eq, worN=f, fs=fs)
ax.semilogx(f, 20 * np.log10(np.abs(h)), color="black", lw=1.2)
ax.plot(diseno.centros_ecualizador(10), g, "o", color="black", ms=3)
ax.set_xlabel("Frecuencia (Hz)")
ax.set_ylabel("Ganancia (dB)")
ax.set_ylim(-10, 10)
ax.axhline(0, color="0.85", lw=0.5)
limpia(ax)
guarda(fig, "65-ecualizador.png")
