"""Filtros adaptativos LMS y NLMS: la referencia de dsp::FiltroNLMS de
dsp_voz.h, con las mismas operaciones muestra a muestra.

Con la referencia x (el ruido, o la voz del altavoz en el eco) y la
señal deseada d (el micrófono principal):
    y[n] = wᵀ·x_n,   x_n = (x[n], x[n−1], …, x[n−L+1])
    e[n] = d[n] − y[n]                     ← la salida «limpia»
    LMS  (Widrow y Hoff, 1960):  w ← w + μ·e[n]·x_n
    NLMS:                        w ← w + μ·e[n]·x_n / (ε + x_nᵀx_n)
El LMS es estable en media cuadrática si 0 < μ < 2/(L·σx²) (cota
habitual con entrada blanca de potencia σx²); el NLMS, si 0 < μ < 2,
sea cual sea el nivel de la entrada.

Detector de doble habla de Geigel: si |d[n]| > umbral · máx|x| de las
últimas L muestras, también habla la persona cercana; se congela la
adaptación «retencion» muestras para que el filtro no aprenda su voz
como si fuera eco.
"""
from __future__ import annotations

import numpy as np


def nlms(x, d, L, mu, normalizado=True, eps=1e-6, geigel=None,
         retencion=0, h_real=None, cada=1):
    """(e, w, historia): salida, coeficientes finales y, si h_real, el
    desajuste ‖w − h‖²/‖h‖² en dB cada «cada» muestras."""
    x = np.asarray(x, float)
    d = np.asarray(d, float)
    w = np.zeros(L)
    xn = np.zeros(L)
    pot = 0.0                      # xᵀx, llevado al día por recursión
    e = np.zeros(len(d))
    hist = []
    congelado = 0
    for n in range(len(d)):
        viejo = xn[-1]
        xn[1:] = xn[:-1]
        xn[0] = x[n]
        pot += x[n] * x[n] - viejo * viejo
        if pot < 0:
            pot = 0.0
        y = w @ xn
        e[n] = d[n] - y
        if geigel is not None and abs(d[n]) > geigel * np.max(np.abs(xn)):
            congelado = retencion
        if congelado > 0:
            congelado -= 1
        else:
            paso = mu * e[n] / (eps + pot) if normalizado else mu * e[n]
            w += paso * xn
        if h_real is not None and n % cada == 0:
            hist.append(10 * np.log10(np.sum((w - h_real) ** 2)
                                      / np.sum(h_real ** 2)))
    return e, w, np.array(hist)


def lms(x, d, L, mu, **kw):
    return nlms(x, d, L, mu, normalizado=False, **kw)


def mu_max_lms(L, sigma2):
    """Cota de estabilidad en media cuadrática del LMS con entrada
    blanca y gaussiana: 2/((L + 2)·σx²). Sale de exigir que el factor
    1 − 2μσ² + μ²σ⁴(L + 2) de pendiente_db() sea menor que 1, como en
    el capítulo de voz; para L grande se reduce a la habitual 2/(L·σ²)."""
    return 2.0 / ((L + 2) * sigma2)


def constante_tiempo(mu, sigma2):
    """Muestras para que el error cuadrático medio de un modo con
    autovalor σx² caiga e veces: τ ≈ 1/(2·μ·σx²) (μ pequeño)."""
    return 1.0 / (2 * mu * sigma2)


def pendiente_db(mu, sigma2, L):
    """dB por muestra que baja el desajuste del LMS con entrada blanca
    y gaussiana: 10·log10(1 − 2μσ² + μ²σ⁴(L + 2)), lejos del suelo
    de ruido. Si μ es pequeño, ≈ −8,69·μ·σ² dB por muestra."""
    return 10 * np.log10(1 - 2 * mu * sigma2 + mu * mu * sigma2 ** 2
                         * (L + 2))


def respuesta_sala(L, fs, t60, semilla=3, retardo=0):
    """Respuesta al impulso de una sala de juguete: ruido con
    envolvente exponencial que cae 60 dB en t60 segundos."""
    rng = np.random.default_rng(semilla)
    n = np.arange(L - retardo)
    h = rng.normal(0, 1, L - retardo) * 10 ** (-3 * n / (t60 * fs))
    h = np.concatenate([np.zeros(retardo), h])
    return 0.5 * h / np.sqrt(np.sum(h ** 2))


def erle_db(d, e, desde=0):
    """Mejora de la atenuación del eco: 10·log10(Σd²/Σe²)."""
    return 10 * np.log10(np.sum(d[desde:] ** 2) / np.sum(e[desde:] ** 2))
