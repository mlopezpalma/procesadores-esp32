"""Límites de uso de la pasarela (capítulo 71).

Cada dispositivo tiene dos límites:
- un cubo de fichas (token bucket) para las peticiones por minuto, que
  deja pasar ráfagas cortas pero no un bucle que pregunta sin parar;
- un presupuesto de tokens de la API por día (entrada + salida), que
  acota el coste aunque las peticiones sean pocas y muy largas.

El reloj se inyecta para poder probarlo sin esperar.
"""
from __future__ import annotations

import threading
import time
from dataclasses import dataclass, field
from typing import Callable


class LimiteSuperado(Exception):
    """La petición no pasa; espera_s es la espera (Retry-After)."""

    def __init__(self, motivo: str, espera_s: float):
        super().__init__(motivo)
        self.motivo = motivo
        self.espera_s = espera_s


@dataclass
class CuboFichas:
    """Como mucho «capacidad» fichas; entran por_minuto/60 por s."""
    capacidad: float
    por_minuto: float
    reloj: Callable[[], float] = time.monotonic
    fichas: float = field(init=False)
    _t: float = field(init=False)

    def __post_init__(self):
        self.fichas = self.capacidad
        self._t = self.reloj()

    def _reponer(self) -> None:
        ahora = self.reloj()
        self.fichas = min(self.capacidad,
                          self.fichas + (ahora - self._t)
                          * self.por_minuto / 60.0)
        self._t = ahora

    def tomar(self) -> None:
        """Gasta una ficha o lanza LimiteSuperado con la espera."""
        self._reponer()
        if self.fichas >= 1.0:
            self.fichas -= 1.0
            return
        falta = 1.0 - self.fichas
        raise LimiteSuperado("demasiadas peticiones",
                             falta * 60.0 / self.por_minuto)


@dataclass
class Presupuesto:
    """Tokens por día natural (UTC) para un dispositivo."""
    tokens_dia: int
    reloj: Callable[[], float] = time.time
    gastados: int = 0
    _dia: int = -1

    def _dia_actual(self) -> int:
        return int(self.reloj() // 86400)

    def comprobar(self) -> None:
        dia = self._dia_actual()
        if dia != self._dia:
            self._dia, self.gastados = dia, 0
        if self.gastados >= self.tokens_dia:
            espera = 86400 - self.reloj() % 86400
            raise LimiteSuperado("presupuesto diario agotado", espera)

    def anotar(self, tokens: int) -> None:
        self._dia_actual()
        self.gastados += tokens


class Limitador:
    """Los dos límites de cada dispositivo, con un cerrojo."""

    def __init__(self, por_minuto: float, rafaga: float,
                 tokens_dia: int,
                 reloj_mono: Callable[[], float] = time.monotonic,
                 reloj_real: Callable[[], float] = time.time):
        self.cubo = CuboFichas(rafaga, por_minuto, reloj_mono)
        self.presupuesto = Presupuesto(tokens_dia, reloj_real)
        self._cerrojo = threading.Lock()

    def entrar(self) -> None:
        with self._cerrojo:
            self.presupuesto.comprobar()
            self.cubo.tomar()

    def anotar(self, tokens: int) -> None:
        with self._cerrojo:
            self.presupuesto.anotar(tokens)
