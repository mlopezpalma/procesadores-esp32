"""Espejo en Python de decision.h (proyecto 76a).

Mismas reglas y la misma aritmética: las probabilidades y los umbrales
se comparan en float32, como en la placa, para que el arnés de C++ y
este módulo den exactamente las mismas acciones.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np

NADA, INICIO, FOTO, FIN = 0, 1, 2, 4


@dataclass
class Parametros:
    umbral_alto: float = 0.60
    umbral_bajo: float = 0.40
    k: int = 3
    n: int = 5
    fin_ms: int = 5000
    entre_fotos_ms: int = 2000
    max_fotos: int = 5


@dataclass
class Entrada:
    t: int                    # ms desde el arranque
    p: float                  # probabilidad de persona
    armada: bool = True
    privada: bool = False


class Decision:
    def __init__(self, par: Parametros | None = None):
        self.par = par or Parametros()
        self.ventana = 0
        self.activo = False
        self.evento = 0
        self.t_inicio = self.t_persona = self.t_foto = 0
        self.fotos = 0

    def _cerrar(self) -> int:
        if not self.activo:
            return NADA
        self.activo = False
        return FIN

    def paso(self, e: Entrada) -> int:
        par = self.par
        if e.privada or not e.armada:
            self.ventana = 0
            return self._cerrar()
        p = np.float32(e.p)
        alto = np.float32(par.umbral_alto)
        bajo = np.float32(par.umbral_bajo)
        mascara = (1 << par.n) - 1
        self.ventana = ((self.ventana << 1) | int(p >= alto)) & mascara
        if not self.activo:
            if bin(self.ventana).count("1") < par.k:
                return NADA
            self.activo = True
            self.evento += 1
            self.t_inicio = self.t_persona = self.t_foto = e.t
            self.fotos = 1
            return INICIO | FOTO
        a = NADA
        if p >= bajo:
            self.t_persona = e.t
        if (p >= alto and self.fotos < par.max_fotos
                and e.t - self.t_foto >= par.entre_fotos_ms):
            self.fotos += 1
            self.t_foto = e.t
            a |= FOTO
        if e.t - self.t_persona >= par.fin_ms:
            self.ventana = 0
            a |= self._cerrar()
        return a


def recorrer(ps, periodo_ms: int = 200, par: Parametros | None = None):
    """Pasa una secuencia de probabilidades (una cada periodo_ms) y
    devuelve la lista de (t, acciones) con acciones != NADA."""
    d = Decision(par)
    res = []
    for i, p in enumerate(ps):
        a = d.paso(Entrada(i * periodo_ms, float(p)))
        if a:
            res.append((i * periodo_ms, a))
    return res
