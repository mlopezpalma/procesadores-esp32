"""Figura 80 — Convergencia del LMS (L = 32, entrada blanca de σ² = 1,
ruido de medida de 10⁻³) para tres pasos μ, con la recta teórica
10·log10(1 − 2μσ² + μ²σ⁴(L + 2)) dB por muestra, y del NLMS con
μ = 0,5. Por encima de 2/(L·σ²) = 0,0625 el LMS diverge.
Salida: png/80-lms.png.
"""
import numpy as np

from _f80 import guarda, limpia, plt
from voz import adaptativos as A

L = 32
rng = np.random.default_rng(6)
h = rng.normal(0, 1, L) * np.exp(-np.arange(L) / 6)
h /= np.linalg.norm(h)
x = rng.normal(0, 1, 3000)
d = np.convolve(x, h)[:3000] + 1e-3 * rng.normal(size=3000)
n = np.arange(3000)
fig, a = plt.subplots(figsize=(4.7, 2.8))
for mu, gris, ls in ((0.002, "0.6", "-"), (0.005, "0.35", "-"),
                     (0.02, "black", "-")):
    _, _, hi = A.lms(x, d, L, mu, h_real=h)
    a.plot(n, hi, color=gris, lw=1.0, ls=ls, label=f"LMS μ = {mu:g}".replace(".", ","))
    a.plot(n, A.pendiente_db(mu, 1.0, L) * n, color=gris, lw=0.6, ls=":")
_, _, hi = A.nlms(x, d, L, 0.5, h_real=h)
a.plot(n, hi, color="black", lw=1.0, ls="--", label="NLMS μ = 0,5")
_, _, hi = A.lms(x, d, L, 0.07, h_real=h)
a.plot(n[:400], hi[:400], color="black", lw=0.8, ls="-.",
       label="LMS μ = 0,07 > 2/(Lσ²): diverge")
a.set_ylim(-80, 20)
a.set_xlabel("Muestra n")
a.set_ylabel("Desajuste ‖w − h‖²/‖h‖² (dB)")
a.legend(fontsize=7, frameon=False, loc="upper right", ncol=1)
limpia(a)
guarda(fig, "70-lms.png")
