"""Envía imágenes de 32×32 a la placa (ejercicio 9 del cap. 68).

La placa (soluciones/68-e9-imagen-por-serie) espera el byte 'i' y
1024 píxeles, y responde «CLASE nombre porcentaje». Este programa
envía imágenes de prueba de datos.formas() y compara la respuesta
con la clase verdadera.

Uso:  python -m tinyml.enviar_imagen --puerto /dev/ttyUSB0 --n 20
"""
from __future__ import annotations

import argparse
import sys

import numpy as np

from . import datos


def trama(img: np.ndarray) -> bytes:
    """'i' seguido de los 1024 píxeles uint8, por filas."""
    img = np.asarray(img)
    assert img.shape == (32, 32)
    return b"i" + img.astype(np.uint8).tobytes()


def respuesta(linea: str) -> tuple[str, float] | None:
    """«CLASE cruz 97.3» → ("cruz", 97.3); otra cosa → None."""
    partes = linea.strip().split()
    if len(partes) != 3 or partes[0] != "CLASE":
        return None
    return partes[1], float(partes[2])


def principal(argv=None) -> int:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--puerto", required=True)
    p.add_argument("--n", type=int, default=20)
    a = p.parse_args(argv)
    import serial  # pyserial
    imgs, clases = datos.formas(a.n, semilla=2026)
    aciertos = 0
    with serial.Serial(a.puerto, 115200, timeout=3) as s:
        s.readline()  # «LISTO» si la placa acaba de arrancar
        for img, c in zip(imgs, clases):
            s.write(trama(img))
            r = respuesta(s.readline().decode("utf-8", "replace"))
            verdad = datos.CLASES_FORMAS[c]
            aciertos += r is not None and r[0] == verdad
            print(f"verdad {verdad:9s} placa {r}")
    print(f"aciertos: {aciertos} de {a.n}")
    return 0


if __name__ == "__main__":
    sys.exit(principal())
