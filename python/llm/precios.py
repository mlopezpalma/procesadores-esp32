"""Precios de la API de Claude y coste de una petición (capítulo 71).

Los precios cambian: aquí están con su fuente y la fecha en que se
consultaron. Antes de presupuestar, vuelve a mirar la página.

Fuente: https://platform.claude.com/docs/en/about-claude/pricing
(tabla «Model pricing», consultada el 2026-12-03). Dólares por millón
de tokens (MTok). Haiku 5.5 tiene dos tramos: hasta 100 000 tokens de
entrada por petición y por encima.
"""
from __future__ import annotations

from dataclasses import dataclass

FUENTE = "https://platform.claude.com/docs/en/about-claude/pricing"
FECHA = "2026-12-03"


@dataclass(frozen=True)
class Tarifa:
    entrada: float          # $/MTok de entrada sin caché
    salida: float           # $/MTok de salida
    cache_lectura: float    # $/MTok leídos de la caché


PRECIOS: dict[str, Tarifa] = {
    "claude-opus-5-5": Tarifa(4.00, 20.00, 0.20),
    "claude-sonnet-5-5": Tarifa(2.00, 10.00, 0.10),
    "claude-haiku-5-5": Tarifa(0.10, 0.50, 0.01),
}
# Haiku 5.5 con más de 100 000 tokens de entrada en la petición
HAIKU_LARGO = Tarifa(0.50, 2.50, 0.05)
UMBRAL_HAIKU = 100_000

# Tokens que añade la API cuando la petición lleva herramientas
# (tool_choice auto), de la tabla «Tool use pricing» de la misma página.
TOKENS_SISTEMA_HERRAMIENTAS = {
    "claude-opus-5-5": 286,
    "claude-sonnet-5-5": 286,
    "claude-haiku-5-5": 286,
}


def tarifa(modelo: str, entrada_total: int = 0) -> Tarifa:
    """Tarifa del modelo; en Haiku depende del tamaño de la entrada."""
    if modelo not in PRECIOS:
        raise KeyError(f"modelo sin precio conocido: {modelo}")
    if modelo == "claude-haiku-5-5" and entrada_total > UMBRAL_HAIKU:
        return HAIKU_LARGO
    return PRECIOS[modelo]


def coste(modelo: str, entrada: int, salida: int,
          cache_lectura: int = 0) -> float:
    """Coste en dólares de una petición con esos tokens.

    entrada: tokens de entrada que no salen de la caché;
    cache_lectura: tokens leídos de la caché (más baratos).
    """
    if min(entrada, salida, cache_lectura) < 0:
        raise ValueError("los tokens no pueden ser negativos")
    t = tarifa(modelo, entrada + cache_lectura)
    return (entrada * t.entrada + salida * t.salida
            + cache_lectura * t.cache_lectura) / 1e6


def coste_mensual(modelo: str, entrada: int, salida: int,
                  peticiones_dia: float, dias: int = 30) -> float:
    """Coste de un mes con peticiones iguales (hipótesis simple)."""
    return coste(modelo, entrada, salida) * peticiones_dia * dias
