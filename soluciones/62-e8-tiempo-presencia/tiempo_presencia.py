"""Capítulo 62, ejercicio 8 — Tiempo con alguien en el salón.

Suma los intervalos en que la presencia está en «on», con los
cambios que da ClienteWS.cambios(). El reloj se pasa como argumento
para que la prueba no tenga que esperar.
"""
from __future__ import annotations

import time
from typing import Callable, Iterable

PRESENCIA = "binary_sensor.presencia_salon_presencia"


def sumar(cambios: Iterable[tuple[str, str, str]],
          reloj: Callable[[], float] = time.monotonic,
          maximo: int | None = None) -> float:
    """Segundos con presencia en «on» tras `maximo` cambios."""
    total, desde = 0.0, None
    for n, (_, _, despues) in enumerate(cambios, 1):
        ahora = reloj()
        if despues == "on" and desde is None:
            desde = ahora                 # empieza un intervalo
        elif despues != "on" and desde is not None:
            total += ahora - desde        # y termina
            desde = None
        if maximo and n >= maximo:
            break
    return total
