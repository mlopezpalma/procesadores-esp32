"""Figura 80 — Diagrama polar del par de micrófonos (retardo y suma)
apuntado a +30°: |B(f, θ)| = |cos(π·f·d·(sen θ − sen θ₀)/c)| a 500 Hz,
1, 2 y 4 kHz. Izquierda, d = 4 cm; derecha, d = 10 cm, con lóbulos de
rejilla por encima de c/(2d) ≈ 1,7 kHz. Escala lineal de 0 a 1.
Salida: png/80-polar.png.
"""
import numpy as np

from _f80 import guarda, plt
from voz import haz

th = np.linspace(-90, 90, 721)
fig, ejes = plt.subplots(1, 2, figsize=(4.7, 2.5),
                         subplot_kw={"projection": "polar"})
estilos = [(500, "0.7", "-"), (1000, "0.45", "-"), (2000, "black", "--"),
           (4000, "black", "-")]
for a, d in zip(ejes, (0.04, 0.10)):
    for f, gris, ls in estilos:
        a.plot(np.radians(th), haz.patron(f, th, d, 30), color=gris, ls=ls,
               lw=1.0, label=f"{f / 1000:g} kHz".replace(".", ","))
    a.set_theta_zero_location("N")
    a.set_theta_direction(-1)
    a.set_thetamin(-90)
    a.set_thetamax(90)
    a.set_rticks([0.5, 1])
    a.set_title(f"d = {d * 100:g} cm", fontsize=7.5)
    a.tick_params(labelsize=7)
h, l = ejes[0].get_legend_handles_labels()
fig.legend(h, l, fontsize=7, frameon=False, loc="lower center", ncol=4)
fig.tight_layout(rect=(0, 0.08, 1, 1))
fig.savefig(guarda.__globals__["AQUI"] / "png" / "70-polar.png", dpi=300)
