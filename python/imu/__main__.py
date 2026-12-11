"""Programas de línea de órdenes del paquete imu (capítulo 21).

  python -m imu calibrar medias.csv
      Lee las líneas «pos,ax,ay,az» que imprime el proyecto 21a
      (pos = 0..5 en el orden de calibracion.POSICIONES), ajusta M y b
      por mínimos cuadrados y escribe la corrección.
  python -m imu filtros
      Ejecuta los tres filtros con los datos sintéticos y escribe el
      error de cada uno.
"""
from __future__ import annotations

import sys

import numpy as np

from . import calibracion, filtros, sintetico


def calibrar(ruta):
    filas = np.loadtxt(ruta, delimiter=",", ndmin=2)
    verdad = calibracion.POSICIONES[filas[:, 0].astype(int)]
    M, b = calibracion.ajustar(verdad, filas[:, 1:4])
    np.set_printoptions(precision=5, suppress=True)
    print("M (escala y desalineación):\n", M)
    print("b (offset, g):", b)
    resto = calibracion.corregir(filas[:, 1:4], M, b) - verdad
    print("residuo máximo tras corregir (mg):",
          round(float(np.abs(resto).max()) * 1000, 2))


def comparar():
    d = sintetico.generar()
    dt = 1 / d["fs"]
    for nombre, f in (("complementario", filtros.Complementario(dt)),
                      ("Kalman", filtros.Kalman(dt)),
                      ("Madgwick", filtros.Madgwick(dt))):
        ea, ec = filtros.error_rms(filtros.ejecutar(f, d), d, 3.0)
        print(f"{nombre:15s} alabeo {ea:5.2f}°  cabeceo {ec:5.2f}°")


if __name__ == "__main__":
    if len(sys.argv) >= 3 and sys.argv[1] == "calibrar":
        calibrar(sys.argv[2])
    elif len(sys.argv) >= 2 and sys.argv[1] == "filtros":
        comparar()
    else:
        print(__doc__)
