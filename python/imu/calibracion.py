"""Calibración del acelerómetro en seis posiciones (capítulo 21).

Modelo: lo medido es  a_med = M·a_verd + b,  con M (3 × 3) la escala
de cada eje y su desalineación, y b el desplazamiento de cero
(offset), en g. En cada una de las seis posiciones (cada eje hacia
arriba y hacia abajo) la gravedad verdadera es ±1 g en un eje.

Cada medida da 3 ecuaciones; seis posiciones dan 18 para 12
incógnitas. Se resuelve por mínimos cuadrados: [a_verd, 1]·X = a_med,
con X (4 × 3) = [Mᵀ; bᵀ].
"""
from __future__ import annotations

import numpy as np

POSICIONES = np.array([[1, 0, 0], [-1, 0, 0], [0, 1, 0],
                       [0, -1, 0], [0, 0, 1], [0, 0, -1]], float)


def ajustar(verdad, medida):
    """(M, b) por mínimos cuadrados. verdad y medida: (N, 3)."""
    verdad, medida = np.asarray(verdad), np.asarray(medida)
    A = np.column_stack([verdad, np.ones(len(verdad))])
    X, *_ = np.linalg.lstsq(A, medida, rcond=None)
    return X[:3].T, X[3]


def simple(medias):
    """Fórmula de bolsillo con las 6 medias en el orden de POSICIONES:
    offset = (a₊ + a₋)/2 y escala = (a₊ − a₋)/2 en cada eje."""
    m = np.asarray(medias)
    mas = np.array([m[0, 0], m[2, 1], m[4, 2]])
    menos = np.array([m[1, 0], m[3, 1], m[5, 2]])
    return (mas - menos) / 2, (mas + menos) / 2


def corregir(medida, M, b):
    """a_verd ≈ M⁻¹·(a_med − b), para una o varias medidas."""
    return np.linalg.solve(M, (np.asarray(medida) - b).T).T


def simular(M, b, ruido=0.004, muestras=200, semilla=2):
    """Medidas sintéticas de las 6 posiciones con un sensor (M, b)."""
    rng = np.random.default_rng(semilla)
    verdad = np.repeat(POSICIONES, muestras, axis=0)
    medida = verdad @ np.asarray(M).T + b
    return verdad, medida + rng.normal(0, ruido, medida.shape)
