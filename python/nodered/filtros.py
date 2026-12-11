"""Los filtros del capítulo 63, en Python, para contarlos y dibujarlos.

- banda_muerta(): lo que deja pasar el nodo «filter» (tipo rbe) de
  Node-RED 5.0.10 en modo «deadband» o «deadbandEq», comparando con
  el último valor que dejó salir (inout = "out"). Sigue rbe.js del
  núcleo: el primer valor siempre pasa.
- histeresis(): los avisos que da el subflujo «Umbral con
  histéresis» (funciones/umbral-histeresis.js).
- serie_sintetica(): un día de temperatura cada 10 s, con su ruido,
  para el capítulo y las pruebas (semilla fija).
"""
from __future__ import annotations

import math
import random


def banda_muerta(valores, banda: float, igual: bool = True,
                 con_entrada: bool = False) -> list[int]:
    """Índices de los valores que salen del filtro.

    igual=True es «deadbandEq»: pasa si |v − último| ≥ banda;
    igual=False es «deadband»: pasa solo si es estrictamente mayor.
    con_entrada=False compara con el último que salió (inout "out");
    True, con el último que llegó (inout "in").
    """
    salen, ultimo = [], None
    for i, v in enumerate(valores):
        if ultimo is None:
            ultimo = v - banda - 1          # como rbe.js: el 1.º pasa
        d = abs(v - ultimo)
        if d > banda or (igual and d == banda):
            salen.append(i)
            ultimo = v
        if con_entrada:
            ultimo = v
    return salen


def histeresis(valores, alto: float, bajo: float) -> list[tuple[int, str]]:
    """(índice, "alerta" | "fin") de cada aviso. Exige bajo < alto."""
    if not bajo < alto:
        raise ValueError("bajo debe ser menor que alto")
    avisos, activa = [], False
    for i, v in enumerate(valores):
        if not activa and v > alto:
            activa = True
            avisos.append((i, "alerta"))
        elif activa and v < bajo:
            activa = False
            avisos.append((i, "fin"))
    return avisos


def cruces_sin_histeresis(valores, umbral: float) -> int:
    """Avisos de un umbral único: uno cada vez que se cruza hacia arriba."""
    return sum(1 for a, b in zip(valores, valores[1:])
               if a <= umbral < b)


def serie_sintetica(horas: float = 24, periodo_s: float = 10,
                    media: float = 21.0, amplitud: float = 2.0,
                    ruido: float = 0.05, semilla: int = 63) -> list[float]:
    """Temperatura de una sala: una onda diaria más ruido gaussiano,
    redondeada a 0,1 °C como la publica el 59b."""
    rnd = random.Random(semilla)
    n = int(horas * 3600 / periodo_s)
    return [round(media + amplitud * math.sin(2 * math.pi * i
                                              * periodo_s / 86400)
                  + rnd.gauss(0, ruido), 1) for i in range(n)]
