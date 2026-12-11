"""Paquete imu del capítulo 21: datos sintéticos, filtros y calibración.

- sintetico: movimiento con verdad conocida y lecturas de una IMU
  (acelerómetro en g, giróscopo en °/s) con sesgo y ruido.
- filtros: complementario, Kalman y Madgwick, paso a paso, igual que
  el archivo filtros_imu.h del proyecto 21e.
- calibracion: calibración del acelerómetro en seis posiciones por
  mínimos cuadrados.
- espectro: FFT de vibraciones y frecuencia aparente por aliasing.
"""
from . import calibracion, espectro, filtros, sintetico  # noqa: F401
