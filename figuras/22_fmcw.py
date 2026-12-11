"""Figura 22-fmcw: la figura clave del capítulo. Arriba, la
frecuencia de la rampa emitida y del eco de un blanco a 4,2 m
(retraso τ = 2R/c, exagerado ×100 para que se vea); la distancia
vertical entre las dos es la frecuencia de batido fb = S·τ. Abajo,
el espectro de la señal de batido simulada con python/radar/fmcw.py
para dos blancos a 1,5 m y 4,2 m: cada pico es un blanco.
Parámetros: banda de 24,00–24,25 GHz (hoja de datos del LD2410);
rampa de 100 µs y muestreo a 2 MHz supuestos.
"""
import sys

import matplotlib.pyplot as plt
import numpy as np

import tiempos

sys.path.insert(0, str(tiempos.AQUI.parent / "python"))
from radar import fmcw  # noqa: E402

p = fmcw.Parametros()
fig, (a1, a2) = plt.subplots(2, 1, figsize=(4.7, 3.8),
                             gridspec_kw={"height_ratios": [1, 1.1]})
t = np.linspace(0, 2 * p.Tc, 800)
exag = 100
tau = 2 * 4.2 / fmcw.C * exag


def rampa(t, retraso=0.0):
    tt = (t - retraso) % p.Tc
    return p.S * tt / 1e6           # MHz por encima de 24 GHz


a1.plot(t * 1e6, rampa(t), color="black", lw=1.0, label="emitida")
a1.plot(t * 1e6, rampa(t, tau), color="0.5", lw=1.0, ls="--",
        label="eco (retraso ×100)")
t0 = 60e-6
a1.annotate("", (t0 * 1e6, rampa(t0)), (t0 * 1e6, rampa(t0, tau)),
            arrowprops=dict(arrowstyle="<->", lw=0.6))
a1.text(t0 * 1e6 + 3, (rampa(t0) + rampa(t0, tau)) / 2, "fb = S·τ",
        fontsize=7, va="center")
a1.set_ylabel("f − 24 GHz (MHz)")
a1.set_xlabel("tiempo (µs)")
a1.set_xlim(0, 200)
a1.legend(fontsize=7, frameon=False, loc="upper left")
x = fmcw.senal_if([(1.5, 0, 1), (4.2, 0, 1)], p, ruido=0.002)
d, a = fmcw.perfil(x, p)
db = 20 * np.log10(a / a.max() + 1e-6)
a2.plot(d, db, color="black", lw=0.8)
for r in (1.5, 4.2):
    fb = 2 * p.S * r / fmcw.C / 1e3
    a2.annotate(f"{r:g} m\nfb ≈ {fb:.0f} kHz".replace(".", ","),
                (r, 0 if r < 2 else -18), (r + 0.4, -8 if r < 2 else -6),
                fontsize=7, arrowprops=dict(arrowstyle="->", lw=0.5))
a2.set_xlim(0, 7)
a2.set_ylim(-60, 5)
a2.set_xlabel("distancia = fb·c/(2S) (m)")
a2.set_ylabel("amplitud (dB)")
a2.text(6.9, -55, "resolución c/2B ≈ 0,6 m", ha="right", fontsize=7)
for ax in (a1, a2):
    for lado in ("right", "top"):
        ax.spines[lado].set_visible(False)
fig.tight_layout()
fig.savefig(tiempos.AQUI / "png/22-fmcw.png", dpi=300)
