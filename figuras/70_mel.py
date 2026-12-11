"""Figura 80 — Arriba, el banco de 26 filtros triangulares en escala
mel de 0 a 8 kHz con una FFT de 512 a 16 kHz (31,25 Hz por cajón):
estrechos abajo y anchos arriba. Abajo, los 13 MFCC de la voz
sintética, trama a trama (10 ms). Salida: png/80-mel.png.
"""
import numpy as np

from _f80 import guarda, limpia, plt
from voz import mfcc as M, senales as S

B = M.banco_mel()
f = np.arange(B.shape[1]) * M.FS / M.NFFT
s, _ = S.voz_sintetica(3.0)
c = M.mfcc(s)
fig, (a1, a2) = plt.subplots(2, 1, figsize=(4.7, 3.8),
                             gridspec_kw={"height_ratios": [1, 1.2]})
for m in range(B.shape[0]):
    a1.plot(f / 1000, B[m], color="black" if m % 2 else "0.55", lw=0.8)
a1.set_xlabel("Frecuencia (kHz)")
a1.set_ylabel("Peso")
limpia(a1)
t = np.arange(c.shape[0]) * M.SALTO / M.FS
v = c[:, 1:]
lim = np.max(np.abs(v))
a2.pcolormesh(t, np.arange(1, 13), v.T, cmap="Greys", vmin=-lim, vmax=lim,
              shading="auto", rasterized=True)
a2.set_xlabel("Tiempo (s)")
a2.set_ylabel("Coeficiente c1…c12")
guarda(fig, "70-mel.png")
