"""Espejo en Python de imagen.h (proyecto 76a): zonas de privacidad y
reducción por bloques a la entrada de 96 × 96 de la red."""
from __future__ import annotations

import numpy as np


def enmascarar(img: np.ndarray, zonas, valor: int = 0) -> int:
    """Tapa las zonas (x, y, w, h) en img (alto × ancho, uint8), que se
    modifica; devuelve los píxeles distintos tapados."""
    tapa = np.zeros(img.shape, dtype=bool)
    alto, ancho = img.shape
    for x, y, w, h in zonas:
        f0, f1 = max(y, 0), min(y + h, alto)
        c0, c1 = max(x, 0), min(x + w, ancho)
        tapa[f0:f1, c0:c1] = True
    img[tapa] = valor
    return int(tapa.sum())


def reducir(img: np.ndarray, lado: int = 96) -> np.ndarray:
    """Cuadrado central reducido a lado × lado con la media entera
    (truncada) de cada bloque, como en la placa."""
    alto, ancho = img.shape
    s = min(ancho, alto)
    x0, y0 = (ancho - s) // 2, (alto - s) // 2
    out = np.empty((lado, lado), dtype=np.uint8)
    for i in range(lado):
        f0, f1 = y0 + i * s // lado, y0 + (i + 1) * s // lado
        for j in range(lado):
            c0, c1 = x0 + j * s // lado, x0 + (j + 1) * s // lado
            bloque = img[f0:f1, c0:c1].astype(np.uint32)
            out[i, j] = bloque.sum() // bloque.size
    return out


def tamanos_de_bloque(entrada: int = 240, lado: int = 96) -> list[int]:
    """Lado de cada bloque al pasar de entrada a lado píxeles."""
    return [(i + 1) * entrada // lado - i * entrada // lado
            for i in range(lado)]
