"""Figura 65 — Espectrograma de una señal de prueba a 16 kHz (la del
proyecto 65e): un barrido de 100 Hz a 6 kHz en 2 s, un tono DTMF «5»
(770 + 1336 Hz) y ruido blanco de fondo a −60 dBFS. FFT de 512 puntos
con ventana de Hann y solape del 75 % (dsp.receptor_audio). Señal
sintética con semilla fija. Las rayas verticales son los saltos
bruscos al empezar y acabar cada trozo: un corte tiene un espectro
ancho. Salida: png/65-espectrograma.png.
"""
import numpy as np
from scipy import signal

from _f65 import guarda, plt
from dsp import analisis, receptor_audio

fs = 16000
rng = np.random.default_rng(65)
t = np.arange(int(2.0 * fs)) / fs
barrido = 0.5 * signal.chirp(t, 100, 2.0, 6000, method="logarithmic")
dtmf = analisis.tono_dtmf("5", fs, int(0.6 * fs), 0.25)
x = np.concatenate([barrido, np.zeros(int(0.2 * fs)), dtmf])
x = x + 10 ** (-60 / 20) * rng.normal(size=len(x))
tt, ff, db = receptor_audio.espectrograma(np.round(x * 32767), fs)
fig, ax = plt.subplots(figsize=(4.7, 2.6))
m = ax.pcolormesh(tt, ff / 1000, db, cmap="gray_r", vmin=-100, vmax=0,
                  shading="auto")
ax.set_xlabel("Tiempo (s)")
ax.set_ylabel("Frecuencia (kHz)")
c = fig.colorbar(m, ax=ax, pad=0.02)
c.set_label("dBFS")
ax.text(2.45, 2.0, "DTMF «5»", ha="center", fontsize=7)
ax.text(1.0, 6.6, "barrido logarítmico", ha="center", fontsize=7)
guarda(fig, "65-espectrograma.png")
