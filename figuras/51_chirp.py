"""Figura 51-chirp: la modulación LoRa (CSS) vista en frecuencia y en un espectrograma.

Arriba, la frecuencia instantánea de una trama a SF7 y BW 125 kHz: ocho chirps
ascendentes de preámbulo, dos descendentes de sincronía (el SX1276 suma 4,25
símbolos al preámbulo programado) y cuatro símbolos de datos. Cada símbolo de
datos es el mismo chirp desplazado cíclicamente: empieza en la frecuencia
k·BW/2^SF, sube hasta +BW/2, salta a −BW/2 y sigue subiendo. Con SF bits por
símbolo hay 2^SF desplazamientos posibles.
Abajo, el espectrograma de esa misma señal sintetizada en banda base (numpy).
"""
import numpy as np
import matplotlib.pyplot as plt

from _mensajes import guardar

SF, BW = 7, 125e3
N = 2 ** SF
TS = N / BW
FS = 4 * BW                               # muestreo de la señal sintetizada
DATOS = [0, 32, 96, 64]                   # valores de 0 a 127 (7 bits)


def chirp(k, bajada=False, fraccion=1.0):
    """Muestras de un símbolo: frecuencia lineal de −BW/2 a +BW/2 con desplazamiento k."""
    t = np.arange(int(TS * FS * fraccion)) / FS
    f = ((k / N) * BW + BW * t / TS) % BW - BW / 2
    if bajada:
        f = -f
    return t, f


partes, t0, tiempos_f = [], 0.0, []
for i in range(8):
    partes.append(chirp(0))
for _ in range(2):
    partes.append(chirp(0, bajada=True))
partes.append(chirp(0, bajada=True, fraccion=0.25))
for k in DATOS:
    partes.append(chirp(k))
ts, fs = [], []
for t, f in partes:
    ts.append(t + t0)
    fs.append(f)
    t0 += t[-1] + 1 / FS
t = np.concatenate(ts)
f = np.concatenate(fs)
fase = 2 * np.pi * np.cumsum(f) / FS
ruido = np.random.default_rng(1).normal(size=(2, len(fase)))
señal = np.exp(1j * fase) + 0.35 * (ruido[0] + 1j * ruido[1])   # I + jQ

fig, (a1, a2) = plt.subplots(2, 1, figsize=(4.7, 3.9), sharex=True)
a1.plot(t * 1e3, f / 1e3, color="black", lw=0.8)
a1.set_ylabel("frecuencia (kHz)", fontsize=7)
a1.set_ylim(-75, 95)
for x0, x1, txt in ((0, 8 * TS, "preámbulo: 8 chirps"),
                    (8 * TS, 10.25 * TS, "sincronía\n2,25"),
                    (10.25 * TS, 14.25 * TS, "datos: 0, 32, 96, 64")):
    a1.annotate("", xy=(x1 * 1e3, 72), xytext=(x0 * 1e3, 72),
                arrowprops=dict(arrowstyle="<->", lw=0.6, color="0.3"))
    a1.text((x0 + x1) / 2 * 1e3, 76, txt, ha="center", va="bottom", fontsize=7)
a1.axhline(62.5, color="0.6", lw=0.5, ls=":")
a1.axhline(-62.5, color="0.6", lw=0.5, ls=":")
a1.text(t[-1] * 1e3, -70, "±BW/2", ha="right", fontsize=7, color="0.4")
a1.tick_params(labelsize=7)
a2.specgram(señal, NFFT=64, Fs=FS / 1e3, noverlap=56, cmap="Greys",
            sides="twosided", scale="dB", vmin=-60)
a2.set_ylim(-75, 75)
a2.set_ylabel("frecuencia (kHz)", fontsize=7)
a2.set_xlabel("tiempo (ms)", fontsize=7)
a2.tick_params(labelsize=7)
for a in (a1, a2):
    for lado in ("right", "top"):
        a.spines[lado].set_visible(False)
fig.tight_layout()
guardar(fig, "51-chirp.png")
