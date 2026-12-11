"""Distancia a partir del RSSI con el modelo log-distancia (cap. 46).

Modelo:   RSSI(d) = A - 10·n·log10(d / 1 m) + X
  A  RSSI medio a 1 m (lo que iBeacon llama «Measured Power»)
  n  exponente de pérdidas: 2 en espacio libre (Friis); en interiores
     se ajusta con medidas
  X  sombra y desvanecimiento: normal de media 0 y desviación σ (dB)

Estimación:  d̂ = 10^((A - RSSI) / (10·n))

Con X normal, d̂/d = 10^(X / (10·n)) es log-normal: el error es
multiplicativo (un σ de 6 dB con n = 2 da un factor 10^(6/20) ≈ 2) y
d̂ está sesgada hacia arriba en media. Promediar k muestras
independientes divide σ por √k; las muestras de un mismo sitio no son
independientes (el desvanecimiento lento se repite), y eso es una
hipótesis que hay que comprobar midiendo.
"""
from __future__ import annotations

import math

import numpy as np

C = 299_792_458.0


def perdidas_espacio_libre_db(d_m: float,
                              f_hz: float = 2.44e9) -> float:
    """Friis: FSPL = 20·log10(4·π·d/λ), antenas isótropas."""
    return 20 * math.log10(4 * math.pi * d_m * f_hz / C)


def rssi_modelo(d_m, a_dbm: float, n: float):
    return a_dbm - 10 * n * np.log10(d_m)


def distancia(rssi_dbm, a_dbm: float, n: float):
    """Inversa del modelo, sin corregir el sesgo."""
    return 10 ** ((a_dbm - np.asarray(rssi_dbm, float)) / (10 * n))


def factor_error(sigma_db: float, n: float, k: int = 1) -> float:
    """Factor multiplicativo de ±1σ de d̂ promediando k muestras."""
    return 10 ** (sigma_db / math.sqrt(k) / (10 * n))


def ajustar(d_m, rssi_dbm) -> tuple[float, float]:
    """Mínimos cuadrados de RSSI frente a log10(d): devuelve (A, n)."""
    x = np.log10(np.asarray(d_m, float))
    y = np.asarray(rssi_dbm, float)
    pendiente, a = np.polyfit(x, y, 1)
    return float(a), float(-pendiente / 10)


def simular(d_m, a_dbm: float, n: float, sigma_db: float,
            muestras: int = 2000, k: int = 1, semilla: int = 46):
    """Simula RSSI con ruido y estima la distancia.

    Para cada distancia de d_m genera `muestras` estimaciones, cada
    una promediando k lecturas de RSSI en dB. Devuelve un diccionario
    con las distancias y los percentiles 10, 50 y 90 de d̂ (en m).
    """
    g = np.random.default_rng(semilla)
    d = np.asarray(d_m, float)
    ruido = g.normal(0.0, sigma_db, (muestras, k, d.size)).mean(axis=1)
    est = distancia(rssi_modelo(d, a_dbm, n) + ruido, a_dbm, n)
    p10, p50, p90 = np.percentile(est, [10, 50, 90], axis=0)
    return {"d": d, "p10": p10, "p50": p50, "p90": p90}
