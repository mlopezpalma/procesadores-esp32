"""Análisis de señal de referencia (capítulos 64 y 65): las mismas
operaciones que dsp_analisis.h, escritas con NumPy para comprobar el C++
del ESP32 y para los cálculos del libro.
"""
from __future__ import annotations

import math

import numpy as np

FILAS_DTMF = (697, 770, 852, 941)          # UIT-T Q.23, grupo bajo
COLUMNAS_DTMF = (1209, 1336, 1477, 1633)   # grupo alto
TECLAS = "123A456B789C*0#D"


def goertzel(x, f: float, fs: float) -> float:
    """|X(f)|² con la recursión de Goertzel; coincide con |DFT|² cuando
    f es múltiplo de fs/n."""
    c = 2 * math.cos(2 * math.pi * f / fs)
    s1 = s2 = 0.0
    for v in x:
        s1, s2 = v + c * s1 - s2, s1
    return s1 * s1 + s2 * s2 - c * s1 * s2


def tono_dtmf(tecla: str, fs: float, n: int, amplitud=0.4,
              desvio=0.0) -> np.ndarray:
    i = TECLAS.index(tecla)
    t = np.arange(n) / fs
    ff = FILAS_DTMF[i // 4] * (1 + desvio)
    fc = COLUMNAS_DTMF[i % 4] * (1 + desvio)
    return amplitud * (np.sin(2 * np.pi * ff * t)
                       + np.sin(2 * np.pi * fc * t))


def dtmf(x, fs: float) -> str:
    """La tecla del bloque o «-» (mismo criterio que dsp::dtmf)."""
    x = np.asarray(x, dtype=float)
    n = len(x)
    energia = float(np.sum(x * x))
    pf = [goertzel(x, f, fs) for f in FILAS_DTMF]
    pc = [goertzel(x, f, fs) for f in COLUMNAS_DTMF]
    fi, co = int(np.argmax(pf)), int(np.argmax(pc))
    minimo = 0.1 * energia * n / 2
    if pf[fi] < minimo or pc[co] < minimo:
        return "-"
    if any(k != fi and pf[k] > 0.1 * pf[fi] for k in range(4)):
        return "-"
    if any(k != co and pc[k] > 0.1 * pc[co] for k in range(4)):
        return "-"
    return TECLAS[fi * 4 + co]


def tono_autocorrelacion(x, fs, fmin, fmax) -> float:
    """Frecuencia fundamental por autocorrelación normalizada (igual
    que dsp::tono_autocorrelacion)."""
    x = np.asarray(x, dtype=float)
    n = len(x)
    tmin, tmax = int(fs / fmax), int(fs / fmin) + 1
    if tmax + 2 >= n:
        return 0.0

    def r(t):
        a, b = x[:n - t], x[t:]
        return float(np.dot(a, b) / (math.sqrt(np.dot(a, a) * np.dot(b, b))
                                     + 1e-20))
    rs = {t: r(t) for t in range(tmin - 1, tmax + 2)}
    mejor = max(rs[t] for t in range(tmin, tmax + 1))
    if mejor < 0.5:
        return 0.0
    for t in range(tmin + 1, tmax):
        a, b, c = rs[t - 1], rs[t], rs[t + 1]
        if b >= a and b >= c and b >= 0.9 * mejor:
            den = a - 2 * b + c
            d = 0.5 * (a - c) / den if den else 0.0
            return fs / (t + d)
    return 0.0


def dbfs(x) -> float:
    x = np.asarray(x, dtype=float)
    return 20 * math.log10(math.sqrt(np.mean(x * x)) * math.sqrt(2) + 1e-12)


def zcr(x) -> float:
    s = np.signbit(np.asarray(x, dtype=float))
    return float(np.count_nonzero(s[1:] != s[:-1]) / (len(s) - 1))


def bandas_log(modulo, fs: float, n_fft: int, n_bandas: int,
               fmin: float = 50.0):
    """Agrupa los cajones de una FFT en bandas de anchura logarítmica
    (lo que dibuja el analizador de espectro). Devuelve (bordes, dB)."""
    bordes = fmin * (fs / 2 / fmin) ** (np.arange(n_bandas + 1) / n_bandas)
    k = np.arange(len(modulo)) * fs / n_fft
    db = []
    for lo, hi in zip(bordes[:-1], bordes[1:]):
        sel = (k >= lo) & (k < hi)
        e = np.sum(np.asarray(modulo)[sel] ** 2) if np.any(sel) else 0.0
        db.append(10 * math.log10(e + 1e-20))
    return bordes, np.array(db)
