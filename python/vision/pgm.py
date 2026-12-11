"""Leer y escribir imágenes PGM (P5, grises) y PPM (P6, color) de 8 bits.

Es el formato más sencillo que existe: una cabecera de texto y los
bytes de los píxeles. Lo lee también el arnés de C++ de las pruebas.
"""
from __future__ import annotations

from pathlib import Path

import numpy as np


def escribir(ruta: str | Path, img: np.ndarray) -> None:
    img = np.asarray(img, dtype=np.uint8)
    tipo = b"P6" if img.ndim == 3 else b"P5"
    alto, ancho = img.shape[:2]
    Path(ruta).write_bytes(tipo + b"\n%d %d\n255\n" % (ancho, alto)
                           + img.tobytes())


def leer(ruta: str | Path) -> np.ndarray:
    datos = Path(ruta).read_bytes()
    campos, pos = [], 0
    while len(campos) < 4:                 # tipo, ancho, alto, máximo
        while datos[pos:pos + 1].isspace():
            pos += 1
        if datos[pos:pos + 1] == b"#":     # comentario hasta fin de línea
            pos = datos.index(b"\n", pos) + 1
            continue
        fin = pos
        while not datos[fin:fin + 1].isspace():
            fin += 1
        campos.append(datos[pos:fin])
        pos = fin
    pos += 1                               # un solo blanco tras el máximo
    ancho, alto = int(campos[1]), int(campos[2])
    canales = 3 if campos[0] == b"P6" else 1
    img = np.frombuffer(datos, np.uint8, ancho * alto * canales, pos)
    return img.reshape((alto, ancho, 3) if canales == 3 else (alto, ancho))
