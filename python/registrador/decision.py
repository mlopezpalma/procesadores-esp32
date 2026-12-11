"""Espejo en Python de decision_nodo.h (proyecto 77a).

Las conversiones a entero de 16 bits se hacen en float32, como en
la placa, para que el arnés de C++ dé los mismos bytes.
"""
from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np

from .evento import ANOMALIA, ESPECTRO, LATIDO, NIVEL, NORMAL, Evento


@dataclass
class Parametros:
    min_fuera: int = 2
    confirmar: int = 2
    salir: int = 3
    recordar: int = 60
    latido: int = 60
    max_reintentos: int = 3


@dataclass
class Medida:
    ventanas: int = 4
    fuera_espectro: int = 0
    fuera_nivel: int = 0
    error_max: float = 0.0
    rms_max: float = 0.0
    bateria_mv: int = 0
    activo_ms: int = 0


@dataclass
class EstadoNodo:
    despertares: int = 0
    secuencia: int = 0
    anomalo: bool = False
    seguidas: int = 0
    desde_envio: int = 0
    desde_aviso: int = 0
    pendiente: bool = False
    reintentos: int = 0
    ev: Evento = field(default_factory=Evento)


def _u16(x: float, escala: float) -> int:
    v = np.float32(x) * np.float32(escala)
    return 65535 if v > 65535 else int(v)


def despertar(e: EstadoNodo, m: Medida, p: Parametros | None = None
              ) -> bool:
    p = p or Parametros()
    e.despertares += 1
    e.desde_envio += 1
    e.desde_aviso += 1
    esp = m.fuera_espectro >= p.min_fuera
    niv = m.fuera_nivel >= p.min_fuera
    fuera = esp or niv
    clase = -1
    if fuera != e.anomalo:
        e.seguidas += 1
        if fuera and e.seguidas >= p.confirmar:
            clase = ANOMALIA
        if not fuera and e.seguidas >= p.salir:
            clase = NORMAL
    else:
        e.seguidas = 0
        if e.anomalo and e.desde_aviso >= p.recordar:
            clase = ANOMALIA
    if clase < 0 and e.desde_envio >= p.latido:
        clase = LATIDO
    if clase >= 0:
        if clase != LATIDO:
            e.anomalo = clase == ANOMALIA
            e.seguidas = 0
        if clase == ANOMALIA:
            e.desde_aviso = 0
        e.secuencia += 1
        motivo = ((ESPECTRO if esp else 0) | (NIVEL if niv else 0)) \
            if clase == ANOMALIA else 0
        e.ev = Evento(clase, motivo, e.secuencia, 0,
                      _u16(m.error_max, 100), _u16(m.rms_max, 1000))
        e.pendiente, e.reintentos = True, 0
    elif e.pendiente and e.reintentos >= p.max_reintentos:
        e.pendiente = False
    if not e.pendiente:
        return False
    e.ev.despertares = e.despertares
    e.ev.bateria_mv, e.ev.activo_ms = m.bateria_mv, m.activo_ms
    return True


def confirmar(e: EstadoNodo, ack: bool) -> None:
    e.desde_envio = 0
    if ack:
        e.pendiente = False
    else:
        e.reintentos += 1
