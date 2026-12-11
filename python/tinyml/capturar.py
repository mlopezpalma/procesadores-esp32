"""Captura de datos reales con la placa (proyecto 69a) para entrenar.

La placa espera la orden «g» por el puerto serie, cuenta 3-2-1,
graba una ventana y la envía así:
    VENTANA 64 6
    ax,ay,az,gx,gy,gz        (64 líneas, en g y °/s)
    FIN
Este programa pide cada ventana, la etiqueta con la clase que le
digas y la añade a un CSV: clase, seguida de las 64·6 muestras.

Uso:
    python -m tinyml.capturar --puerto /dev/ttyUSB0 \
        --clase sacudida --n 30 gestos.csv
(en Windows, --puerto COM5; en macOS, /dev/cu.usbserial-…)

Repite con cada clase y con varias personas; después,
    python -m tinyml.capturar --resumen gestos.csv
dice cuántas ventanas hay de cada clase.
"""
from __future__ import annotations

import argparse
import csv
import sys
from collections import Counter
from typing import Iterable, Iterator, TextIO

import numpy as np


def bloques(lineas: Iterable[str]) -> Iterator[np.ndarray]:
    """Extrae las ventanas completas de un flujo de líneas de texto.

    Ignora lo que no esté entre «VENTANA filas columnas» y «FIN», y
    descarta los bloques cortados o con líneas que no son números."""
    filas = None
    for linea in lineas:
        linea = linea.strip()
        if linea.startswith("VENTANA"):
            _, n, m = linea.split()
            filas, esperado, columnas = [], int(n), int(m)
            continue
        if filas is None:
            continue
        if linea == "FIN":
            if len(filas) == esperado:
                yield np.array(filas)
            filas = None
            continue
        try:
            valores = [float(v) for v in linea.split(",")]
        except ValueError:
            filas = None
            continue
        if len(valores) != columnas:
            filas = None
            continue
        filas.append(valores)


def guardar(destino: TextIO, clase: str, ventana: np.ndarray) -> None:
    """Añade una fila «clase, v1, v2, …» al CSV."""
    csv.writer(destino).writerow([clase] +
                                 [f"{v:.4f}" for v in ventana.ravel()])


def leer(ruta: str) -> tuple[np.ndarray, list[str]]:
    """Lee el CSV: ventanas (n, 64, 6) y clases."""
    x, clases = [], []
    with open(ruta, newline="", encoding="utf-8") as f:
        for fila in csv.reader(f):
            clases.append(fila[0])
            x.append(np.array(fila[1:], float).reshape(64, 6))
    return np.array(x), clases


def _lineas_serie(puerto):
    while True:
        yield puerto.readline().decode("utf-8", "replace")


def principal(argv=None) -> int:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("csv")
    p.add_argument("--puerto")
    p.add_argument("--clase")
    p.add_argument("--n", type=int, default=20)
    p.add_argument("--resumen", action="store_true")
    a = p.parse_args(argv)
    if a.resumen:
        _, clases = leer(a.csv)
        for c, k in sorted(Counter(clases).items()):
            print(f"{c:12s} {k:4d}")
        return 0
    import serial  # pyserial
    with serial.Serial(a.puerto, 115200, timeout=5) as s, \
            open(a.csv, "a", newline="", encoding="utf-8") as f:
        lineas = _lineas_serie(s)
        for k in range(a.n):
            input(f"[{k + 1}/{a.n}] Intro y haz «{a.clase}» "
                  "tras la cuenta… ")
            s.write(b"g")
            ventana = next(bloques(lineas))
            guardar(f, a.clase, ventana)
            modulo = np.linalg.norm(ventana[:, :3], axis=1).mean()
            print(f"   guardada: |a| medio = {modulo:.2f} g")
    return 0


if __name__ == "__main__":
    sys.exit(principal())
