"""Espectro de una vibración y frecuencia aparente por aliasing.

Capítulo 21. Una señal muestreada a fs solo puede representar sin
ambigüedad frecuencias hasta fs/2 (Nyquist). Una componente de
frecuencia f aparece en |f − k·fs|, con k el entero más cercano a
f/fs: es el aliasing.
"""
from __future__ import annotations

import numpy as np


def alias(f, fs):
    """Frecuencia aparente (Hz) de un tono f muestreado a fs."""
    return abs(f - round(f / fs) * fs)


def espectro(x, fs):
    """Amplitud de pico de cada componente (unidad de x) con ventana
    de Hann, solo frecuencias positivas. Devuelve (f, amplitud)."""
    x = np.asarray(x, float) - np.mean(x)
    n = len(x)
    w = np.hanning(n)
    X = np.fft.rfft(x * w)
    amp = 2 * np.abs(X) / np.sum(w)
    return np.fft.rfftfreq(n, 1 / fs), amp


def picos(f, amp, n=3, separacion=3):
    """Las n frecuencias con más amplitud, separadas al menos
    `separacion` casillas entre sí."""
    orden = np.argsort(amp)[::-1]
    elegidos = []
    for i in orden:
        if all(abs(i - j) >= separacion for j in elegidos):
            elegidos.append(i)
        if len(elegidos) == n:
            break
    return [(float(f[i]), float(amp[i])) for i in elegidos]


def vibracion(t, componentes, ruido=0.0, semilla=3):
    """Suma de senos [(f, amplitud), ...] más ruido blanco."""
    rng = np.random.default_rng(semilla)
    x = sum(a * np.sin(2 * np.pi * f * t) for f, a in componentes)
    return x + rng.normal(0, ruido, len(t)) if ruido else x
