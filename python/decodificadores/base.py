"""Piezas comunes de los decodificadores de buses del libro.

Una traza es lo que guarda un analizador lógico: varios canales
digitales muestreados a la misma frecuencia. Un decodificador
recorre la traza y devuelve una lista de eventos (bytes, START,
ACK, errores...), igual que las anotaciones de PulseView.

Para añadir un bus nuevo (capítulos 13-19):
  1. Hereda de Decodificador.
  2. Pon `nombre` y la tupla `canales` que necesita.
  3. Escribe `decodificar(traza)` y devuelve eventos en orden
     de tiempo; los fallos van con el campo `error` relleno.
"""
from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field


@dataclass
class Traza:
    """Canales digitales (listas de 0/1) muestreados a `fs` Hz."""

    fs: float
    canales: dict[str, list[int]]

    def __post_init__(self) -> None:
        largos = {len(v) for v in self.canales.values()}
        if len(largos) > 1:
            raise ValueError("todos los canales deben medir igual")

    @property
    def n(self) -> int:
        """Número de muestras de cada canal."""
        return len(next(iter(self.canales.values()), []))

    @property
    def duracion(self) -> float:
        """Duración de la captura en segundos."""
        return self.n / self.fs

    def t(self, i: float) -> float:
        """Instante (s) de la muestra i."""
        return i / self.fs


@dataclass
class Evento:
    """Una anotación del decodificador.

    tipo:   'dato', 'start', 'stop', 'direccion', 'palabra'...
    valor:  el número decodificado, si lo hay.
    error:  texto del fallo; None si el evento es correcto.
    extra:  detalles propios del bus (ACK, R/W, MISO...).
    """

    inicio: float
    fin: float
    tipo: str
    valor: int | None = None
    error: str | None = None
    extra: dict = field(default_factory=dict)

    def __str__(self) -> str:
        v = "" if self.valor is None else f" 0x{self.valor:02X}"
        e = f"  ¡{self.error}!" if self.error else ""
        return f"{self.inicio * 1e6:10.2f} µs  {self.tipo}{v}{e}"


class Decodificador(ABC):
    """Interfaz común a todos los decodificadores del libro."""

    nombre: str = ""
    canales: tuple[str, ...] = ()

    @abstractmethod
    def decodificar(self, traza: Traza) -> list[Evento]:
        """Convierte la traza en eventos ordenados por tiempo."""

    def comprobar_canales(self, traza: Traza) -> None:
        """Falla con un mensaje claro si falta algún canal."""
        faltan = [c for c in self.canales if c not in traza.canales]
        if faltan:
            raise KeyError(f"{self.nombre}: faltan canales {faltan}")


def errores(eventos: list[Evento]) -> list[Evento]:
    """Solo los eventos que llevan error."""
    return [e for e in eventos if e.error]


def valores(eventos: list[Evento], tipo: str = "dato") -> bytes:
    """Los valores de un tipo de evento, como bytes."""
    return bytes(e.valor for e in eventos
                 if e.tipo == tipo and e.valor is not None)


def flanco_bajada(s: list[int], desde: int) -> int:
    """Primer paso 1 -> 0 desde `desde`; -1 si no hay."""
    for i in range(max(desde, 1), len(s)):
        if s[i - 1] == 1 and s[i] == 0:
            return i
    return -1
