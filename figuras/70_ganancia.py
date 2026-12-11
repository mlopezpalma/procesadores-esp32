"""Figura 80 — Ganancia de cada cajón frente a la SNR a posteriori
γ = |X|²/R: sustracción de potencia (α = 1), sustracción con
sobresustracción α = 2 y suelo β = 0,02 (Berouti) y Wiener con
ξ = γ − 1 y g_min = −20 dB. Salida: png/80-ganancia.png.
"""
import numpy as np

from _f80 import guarda, limpia, plt
from voz import reduccion as R

g = np.linspace(-10, 25, 500)
c = R.curvas_ganancia(g)
fig, a = plt.subplots(figsize=(4.7, 2.6))
a.plot(g, c["potencia"], color="0.55", lw=1.6, label="sustracción de potencia (α = 1)")
a.plot(g, c["berouti"], color="black", lw=1.0, ls="--",
       label="sustracción α = 2, β = 0,02")
a.plot(g, c["wiener"], color="black", lw=1.2, label="Wiener, ξ = γ − 1, g_min = −20 dB".replace("_", ""))
a.set_xlabel("SNR a posteriori γ del cajón (dB)")
a.set_ylabel("Ganancia (dB)")
a.set_ylim(-32, 2)
a.axhline(0, color="0.8", lw=0.5)
a.legend(fontsize=7, frameon=False, loc="lower right")
limpia(a)
guarda(fig, "70-ganancia.png")
