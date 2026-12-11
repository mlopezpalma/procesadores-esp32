"""Capítulo 67, ejercicio 7: la misma morfología que morfologia.h."""
from __future__ import annotations

import numpy as np


def erosionar(m: np.ndarray) -> np.ndarray:
    a = m > 0
    out = np.zeros_like(a)
    centro = np.ones_like(a[1:-1, 1:-1])
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            centro &= a[1 + dy:a.shape[0] - 1 + dy,
                        1 + dx:a.shape[1] - 1 + dx]
    out[1:-1, 1:-1] = centro
    return np.where(out, 255, 0).astype(np.uint8)


def dilatar(m: np.ndarray) -> np.ndarray:
    a = np.pad(m > 0, 1)
    alto, ancho = m.shape
    out = np.zeros((alto, ancho), bool)
    for dy in (0, 1, 2):
        for dx in (0, 1, 2):
            out |= a[dy:dy + alto, dx:dx + ancho]
    return np.where(out, 255, 0).astype(np.uint8)


def apertura(m: np.ndarray) -> np.ndarray:
    return dilatar(erosionar(m))
