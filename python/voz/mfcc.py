"""Coeficientes cepstrales en escala mel (MFCC, Davis y Mermelstein,
1980): la referencia de dsp::Mfcc de dsp_voz.h.

Pasos, con los valores por defecto (16 kHz):
1. preénfasis y[n] = x[n] − 0,97·x[n−1] (sube 6 dB por octava las
   frecuencias altas, que en la voz llegan más débiles);
2. tramas de 400 muestras (25 ms) cada 160 (10 ms), ventana de
   Hamming y relleno con ceros hasta 512;
3. espectro de potencia |X_k|², k = 0…256 (31,25 Hz por cajón);
4. 26 filtros triangulares con los centros equiespaciados en mel,
   m = 2595·log10(1 + f/700) (O'Shaughnessy, 1987), de 0 a 8 kHz;
   cada triángulo sube desde el centro del anterior y baja hasta el
   del siguiente, así que en cada cajón los dos filtros que lo cubren
   suman 1;
5. logaritmo natural de la energía de cada filtro;
6. DCT-II ortonormal y se quedan los 13 primeros coeficientes.
"""
from __future__ import annotations

import numpy as np

FS = 16000
VENTANA = 400
SALTO = 160
NFFT = 512
NMEL = 26
NCEP = 13
PREENFASIS = 0.97


def hz_a_mel(f):
    return 2595 * np.log10(1 + np.asarray(f, float) / 700)


def mel_a_hz(m):
    return 700 * (10 ** (np.asarray(m, float) / 2595) - 1)


def bordes(fs=FS, nmel=NMEL, fmin=0.0, fmax=None):
    """nmel + 2 frecuencias (Hz): bordes y centros de los filtros."""
    fmax = fmax or fs / 2
    return mel_a_hz(np.linspace(hz_a_mel(fmin), hz_a_mel(fmax), nmel + 2))


def banco_mel(fs=FS, nfft=NFFT, nmel=NMEL):
    """Matriz nmel × (nfft/2 + 1) de los filtros triangulares."""
    f = np.arange(nfft // 2 + 1) * fs / nfft
    b = bordes(fs, nmel)
    M = np.zeros((nmel, len(f)))
    for m in range(nmel):
        sube = (f - b[m]) / (b[m + 1] - b[m])
        baja = (b[m + 2] - f) / (b[m + 2] - b[m + 1])
        M[m] = np.clip(np.minimum(sube, baja), 0, None)
    return M


def dct_matriz(ncep=NCEP, nmel=NMEL):
    """DCT-II ortonormal: c_i = √(2/M)·Σ log E_m·cos(π·i·(m + ½)/M)."""
    i = np.arange(ncep)[:, None]
    m = np.arange(nmel)[None, :]
    D = np.sqrt(2 / nmel) * np.cos(np.pi * i * (m + 0.5) / nmel)
    D[0] /= np.sqrt(2)
    return D


def mfcc(x, fs=FS, nmel=NMEL, ncep=NCEP):
    """Matriz tramas × ncep de los MFCC de la señal x."""
    x = np.asarray(x, float)
    y = np.append(x[0], x[1:] - PREENFASIS * x[:-1])
    w = np.hamming(VENTANA)
    M = banco_mel(fs, NFFT, nmel)
    D = dct_matriz(ncep, nmel)
    salida = []
    for i in range(0, len(y) - VENTANA + 1, SALTO):
        X = np.fft.rfft(y[i:i + VENTANA] * w, NFFT)
        p = X.real ** 2 + X.imag ** 2
        salida.append(D @ np.log(np.maximum(M @ p, 1e-10)))
    return np.array(salida)


def cajones_por_filtro(fs=FS, nfft=NFFT, nmel=NMEL):
    """Cuántos cajones de la FFT caen dentro de cada triángulo."""
    return (banco_mel(fs, nfft, nmel) > 0).sum(1)
