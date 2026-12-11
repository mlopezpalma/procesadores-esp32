"""Efectos y dinámica de audio de referencia (capítulo 65): las mismas
ecuaciones que dsp_efectos.h, en Python, para las pruebas y las figuras.
"""
from __future__ import annotations

import math

import numpy as np


def recorte_suave(x):
    x = np.asarray(x, dtype=float)
    return np.where(x >= 1, 1.0, np.where(x <= -1, -1.0,
                                          1.5 * x - 0.5 * x ** 3))


def eco(x, d: int, realim: float, mezcla: float) -> np.ndarray:
    """y = x + mezcla·w[n−D]; w = x + realim·w[n−D]."""
    w = np.zeros(len(x) + d)
    y = np.empty(len(x))
    for n, v in enumerate(x):
        r = w[n]                      # w[n − D] (desplazado D)
        w[n + d] = v + realim * r
        y[n] = v + mezcla * r
    return y


def peine_g(d: int, t60: float, fs: float) -> float:
    """Ganancia de un peine para que su eco caiga 60 dB en t60."""
    return 10 ** (-3 * d / (t60 * fs))


def schroeder(x, fs, t60, d, g_pt=0.7) -> np.ndarray:
    """4 peines en paralelo y 2 pasa todo en serie (mezcla 1)."""
    x = np.asarray(x, dtype=float)
    n = len(x)
    s = np.zeros(n)
    for k in range(4):
        g = peine_g(d[k], t60, fs)
        y = np.zeros(n)
        for i in range(n):
            y[i] = (x[i - d[k]] + g * y[i - d[k]]) if i >= d[k] else 0.0
        s += y
    s *= 0.25
    for k in (4, 5):
        D = d[k]
        v = np.zeros(n)
        y = np.zeros(n)
        for i in range(n):
            vd = v[i - D] if i >= D else 0.0
            v[i] = s[i] + g_pt * vd
            y[i] = vd - g_pt * v[i]
        s = y
    return s


def curva_compresor(x_db, T, R, W):
    x_db = np.asarray(x_db, dtype=float)
    d = x_db - T
    u = d + W / 2
    codo = x_db + (1 / R - 1) * u * u / (2 * W)
    return np.where(2 * d < -W, x_db, np.where(2 * d > W, T + d / R, codo))


def coef_tiempo(tau, fs):
    return math.exp(-1 / (tau * fs))


def compresor(x, T, R, W, ataque, relaj, fs, ganancia_db=0.0):
    aa, ar = coef_tiempo(ataque, fs), coef_tiempo(relaj, fs)
    nivel = -120.0
    y = np.empty(len(x))
    for i, v in enumerate(x):
        xdb = 20 * math.log10(abs(v) + 1e-9)
        a = aa if xdb > nivel else ar
        nivel = a * nivel + (1 - a) * xdb
        g = float(curva_compresor(nivel, T, R, W)) - nivel + ganancia_db
        y[i] = v * 10 ** (g / 20)
    return y


def tremolo(x, f, fs, prof):
    fase = 0.0
    inc = 2 * math.pi * f / fs
    y = np.empty(len(x))
    for i, v in enumerate(x):
        y[i] = v * (1 - prof * 0.5 * (1 - math.cos(fase)))
        fase += inc
        if fase > 2 * math.pi:
            fase -= 2 * math.pi
    return y


def t60_medido(h, fs) -> float:
    """T60 por la integral de Schroeder (energía que queda), ajustando
    la recta entre −5 y −25 dB y extrapolando a −60 dB."""
    e = np.cumsum(np.asarray(h)[::-1] ** 2)[::-1]
    edc = 10 * np.log10(e / e[0] + 1e-30)
    i5 = int(np.argmax(edc <= -5))
    i25 = int(np.argmax(edc <= -25))
    pend = (edc[i25] - edc[i5]) / ((i25 - i5) / fs)   # dB/s
    return -60 / pend
