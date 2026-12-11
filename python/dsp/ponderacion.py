"""Ponderación A de IEC 61672-1:2013 (capítulo 65).

La norma da la ponderación A como una expresión analítica con cuatro
frecuencias de polo y una constante que la deja en 0 dB a 1 kHz:
    f1 = 20,60 Hz, f2 = 107,7 Hz, f3 = 737,9 Hz, f4 = 12 194 Hz,
    A(f) = 20·log10[ f4²·f⁴ / ((f² + f1²)·√(f² + f2²)·√(f² + f3²)·
           (f² + f4²)) ] − A1000,   A1000 = −2,000 dB.
El filtro analógico equivalente es
    H(s) = k·s⁴ / ((s + ω1)²·(s + ω2)·(s + ω3)·(s + ω4)²),  ωi = 2π·fi,
y su versión digital sale de la transformación bilineal. Se escribe en
secciones de segundo orden para el ESP32.
"""
from __future__ import annotations

import math

import numpy as np
from scipy import signal

F1, F2, F3, F4 = 20.60, 107.7, 737.9, 12194.0
A1000 = -2.000


def a_analitica(f) -> np.ndarray:
    """Ponderación A en dB según la expresión de la norma."""
    f = np.asarray(f, dtype=float)
    num = F4 ** 2 * f ** 4
    den = ((f ** 2 + F1 ** 2) * np.sqrt(f ** 2 + F2 ** 2)
           * np.sqrt(f ** 2 + F3 ** 2) * (f ** 2 + F4 ** 2))
    return 20 * np.log10(num / den) - A1000


def sos_ponderacion_a(fs: float) -> np.ndarray:
    """SOS de la ponderación A para la frecuencia de muestreo fs, con
    la ganancia ajustada a 0 dB exactos a 1 kHz."""
    w = [2 * math.pi * f for f in (F1, F1, F2, F3, F4, F4)]
    z = [0.0] * 4
    p = [-x for x in w]
    zd, pd, kd = signal.bilinear_zpk(z, p, 1.0, fs)
    sos = signal.zpk2sos(zd, pd, kd)
    _, h = signal.sosfreqz(sos, worN=[1000.0], fs=fs)
    sos[0, :3] /= abs(h[0])
    return sos


def error_digital(fs: float, f) -> np.ndarray:
    """Diferencia en dB entre el filtro digital y la expresión de la
    norma en las frecuencias f (debidas a la bilineal cerca de fs/2)."""
    f = np.asarray(f, dtype=float)
    _, h = signal.sosfreqz(sos_ponderacion_a(fs), worN=f, fs=fs)
    return 20 * np.log10(np.abs(h)) - a_analitica(f)
