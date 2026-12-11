"""Capítulo 62 — Presión de vapor, DPV y punto de rocío.

La misma fórmula que el componente propio de ESPHome
(esphome/componentes/deficit_vapor/calculo.h): Magnus con los
coeficientes de Alduchov y Eskridge (1996), sobre agua líquida,
pensada para −40 °C … 50 °C.
"""
from __future__ import annotations

import math

A, B, E0_KPA = 17.625, 243.04, 0.61094   # B en °C, E0 en kPa


def presion_saturacion_kpa(t_c: float) -> float:
    return E0_KPA * math.exp(A * t_c / (t_c + B))


def deficit_kpa(t_c: float, hr: float) -> float:
    """DPV = es(T)·(1 − HR/100); NaN fuera de rango, como en C++."""
    if not (0 <= hr <= 100) or not (-40 <= t_c <= 60):
        return math.nan
    return presion_saturacion_kpa(t_c) * (1 - hr / 100)


def punto_rocio(t_c: float, hr: float) -> float:
    """La inversa de Magnus: la T a la que es(T) = e real."""
    alfa = math.log(hr / 100) + A * t_c / (B + t_c)
    return B * alfa / (A - alfa)
