"""Planificación de envíos del rastreador 78a (la misma lógica que planificador.h).

En cada despertar el nodo sabe si hay posición, cuánto se ha movido desde el
último envío y si la geovalla ha cambiado. El planificador decide si envía y
cuánto duerme, con tres límites:

- La norma (ERC 70-03, subbanda de 868,0–868,6 MHz): ciclo de trabajo del 1 %.
  Tras emitir T(aire), silencio de T(aire)·(1/0,01 − 1) = 99·T(aire).
- La política de uso justo de TTN: 30 s de aire al día por nodo. Se respeta con
  un cubo de fichas (token bucket) que se rellena a 25 s/día y guarda hasta 5 s:
  en cualquier ventana de 24 h se gastan como mucho 5 + 25 = 30 s.
- La batería: despertar cuesta, así que parado se despierta cada 5 minutos y
  envía un latido cada 15; en movimiento despierta y envía cada minuto.

Todo en enteros (segundos, milisegundos y unidades de 1/86 400 ms) para que el
C++ y el Python den exactamente lo mismo.
"""
from __future__ import annotations

from dataclasses import dataclass

DIA = 86_400


@dataclass(frozen=True)
class Reglas:
    t_mov: int = 60             # s entre envíos en movimiento
    t_parado: int = 900         # s entre latidos parado
    t_despertar_parado: int = 300
    d_mov: float = 25.0         # m desde el último envío para decir «se mueve»
    ciclo_inv: int = 100        # 1/ciclo de trabajo (1 %)
    cuota_dia_ms: int = 25_000  # relleno del cubo por día
    cubo_max_ms: int = 5_000    # capacidad del cubo
    t_min: int = 10             # s mínimos de sueño


@dataclass
class Estado:
    """Lo que el nodo guarda en la memoria RTC entre despertares."""
    t: int = 0                  # s desde el primer arranque
    t_ultimo_envio: int = -10**9
    t_permitido: int = 0        # s: fin del silencio del ciclo de trabajo
    cubo: int = 5_000 * DIA     # en 1/86 400 ms; empieza lleno
    t_cubo: int = 0             # s de la última recarga


@dataclass(frozen=True)
class Decision:
    enviar: bool
    dormir: int                 # s
    motivo: str                 # «alarma», «movimiento», «latido», «espera», «cuota», «ciclo»


def recargar(e: Estado, r: Reglas) -> None:
    e.cubo = min(r.cubo_max_ms * DIA, e.cubo + (e.t - e.t_cubo) * r.cuota_dia_ms)
    e.t_cubo = e.t


def decidir(e: Estado, r: Reglas, toa_ms: int, movido_m: float, alarma: bool) -> Decision:
    recargar(e, r)
    movimiento = movido_m > r.d_mov
    intervalo = r.t_mov if movimiento else r.t_parado
    toca = alarma or e.t - e.t_ultimo_envio >= intervalo
    despertar = r.t_mov if movimiento else r.t_despertar_parado
    if not toca:
        return Decision(False, despertar, "espera")
    coste = toa_ms * DIA
    if e.t < e.t_permitido:
        return Decision(False, max(r.t_min, e.t_permitido - e.t), "ciclo")
    if e.cubo < coste:
        falta_s = -(-(coste - e.cubo) // r.cuota_dia_ms)     # techo
        return Decision(False, max(r.t_min, falta_s), "cuota")
    e.cubo -= coste
    e.t_ultimo_envio = e.t
    e.t_permitido = e.t + -(-toa_ms * (r.ciclo_inv - 1) // 1000)
    motivo = "alarma" if alarma else ("movimiento" if movimiento else "latido")
    return Decision(True, despertar, motivo)
