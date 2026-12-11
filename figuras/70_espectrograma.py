"""Figura 80 — Espectrogramas de la voz sintética con ruido blanco a
5 dB de SNR: sin procesar, tras la sustracción espectral (α = 2,
β = 0,02) y tras el filtro de Wiener con SNR a priori dirigida por
decisión. La sustracción deja puntos sueltos («ruido musical»); Wiener
deja un fondo más bajo y uniforme. Salida: png/80-espectrograma.png.
"""
import numpy as np
from scipy import signal

from _f80 import guarda, plt
from voz import reduccion as R, senales as S

s, _ = S.voz_sintetica(5.0)
x, _ = S.mezclar(s, S.ruido_blanco(len(s)), 5)
casos = [("Voz + ruido blanco (SNR 5 dB)", x),
         ("Sustracción espectral", R.procesar(x, R.Parametros(modo="sustraccion"))),
         ("Wiener (dirigido por decisión)", R.procesar(x, R.Parametros(modo="wiener")))]
fig, ejes = plt.subplots(3, 1, figsize=(4.7, 5.2), sharex=True)
for a, (titulo, y) in zip(ejes, casos):
    f, t, P = signal.spectrogram(y[:int(4.5 * 16000)], fs=16000,
                                 window="hann", nperseg=512, noverlap=384)
    db = 10 * np.log10(P + 1e-12)
    a.pcolormesh(t, f / 1000, db, cmap="Greys", vmin=db.max() - 70,
                 vmax=db.max(), shading="auto", rasterized=True)
    a.set_title(titulo, fontsize=7.5, loc="left")
    a.set_ylabel("kHz")
    a.set_ylim(0, 8)
ejes[-1].set_xlabel("Tiempo (s)")
guarda(fig, "70-espectrograma.png")
