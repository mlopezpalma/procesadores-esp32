"""Presupuesto de la cámara 76a: latencia, carga del núcleo 1, falsas
alarmas, almacenamiento en la microSD y tráfico MQTT.

Todo son funciones de las hipótesis que se les pasan; el capítulo
las llama desde calculos/cap76.py con los números del texto.
"""
from __future__ import annotations

import math

import numpy as np

from .decision import Parametros


def latencia_inicio_ms(par: Parametros, periodo_ms: float,
                       t_ciclo_ms: float) -> tuple[float, float]:
    """(mejor, peor) tiempo desde que la persona aparece hasta el aviso
    de INICIO, si la red la ve en todas las imágenes: hacen falta k
    análisis seguidos; en el peor caso acaba de pasar uno."""
    mejor = (par.k - 1) * periodo_ms + t_ciclo_ms
    return mejor, mejor + periodo_ms


def ocupacion(periodo_ms: float, t_ms: float) -> float:
    """Fracción del núcleo que ocupa una tarea periódica."""
    return t_ms / periodo_ms


def tasa_falsas(q: float, k: int, n: int) -> float:
    """Eventos falsos por análisis cuando la escena está vacía y cada
    imagen da un falso positivo con probabilidad q, independiente de
    las demás. Cadena de Markov exacta sobre la ventana de n bits:
    al llegar a k unos, cuenta un evento y la ventana vuelve a cero
    (como decision.h). Supone el evento corto frente al tiempo entre
    falsas alarmas."""
    estados = 1 << n
    P = np.zeros((estados, estados))
    for s in range(estados):
        for bit, prob in ((1, q), (0, 1 - q)):
            t = ((s << 1) | bit) & (estados - 1)
            if bin(t).count("1") >= k:
                t = 0
            P[s, t] += prob
    # distribución estacionaria: autovector de P^T con autovalor 1
    val, vec = np.linalg.eig(P.T)
    pi = np.real(vec[:, np.argmin(np.abs(val - 1))])
    pi = pi / pi.sum()
    tasa = 0.0
    for s in range(estados):
        t1 = ((s << 1) | 1) & (estados - 1)
        if bin(t1).count("1") >= k:
            tasa += pi[s] * q
    return float(tasa)


def tasa_falsas_aprox(q: float, k: int, n: int) -> float:
    """Aproximación para q pequeño: la ventana se llena con k unos
    sobre todo si el último bit es uno y hay k − 1 entre los n − 1
    anteriores: C(n − 1, k − 1)·q^k."""
    return math.comb(n - 1, k - 1) * q ** k


def fotos_por_evento(par: Parametros, dur_s: float) -> int:
    """Fotos de un evento de dur_s segundos con la persona siempre
    visible con p alto."""
    return min(par.max_fotos,
               1 + int(dur_s * 1000 // par.entre_fotos_ms))


def almacenamiento_mb(eventos_dia: float, fotos_evento: float,
                      kb_foto: float, dias: int) -> float:
    return eventos_dia * fotos_evento * kb_foto * dias / 1024


def trafico_mb_dia(eventos_dia: float, fotos_evento: float,
                   kb_foto: float, b_evento: int = 80,
                   b_estado: int = 120, estados_dia: int = 1440,
                   cabecera_b: int = 40) -> float:
    """MB al día por MQTT: dos JSON por evento, sus fotos y un estado
    por minuto, cada mensaje con una cabecera MQTT+TCP+IP supuesta."""
    b = (eventos_dia * (2 * (b_evento + cabecera_b)
                        + fotos_evento * (kb_foto * 1024 + cabecera_b))
         + estados_dia * (b_estado + cabecera_b))
    return b / 1024 ** 2
