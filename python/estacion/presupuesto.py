"""Presupuesto de energía de un nodo que duerme (capítulo 73).

Un ciclo de periodo T tiene tres clases de consumo:
  - fases activas: (duración, corriente) mientras el chip está
    despierto: arranque, WiFi, refresco del panel...;
  - cargas continuas: gastan todo el periodo, duerma o no el chip
    (el SCD41 con su propio ciclo, el divisor de la batería);
  - cargas de sueño: solo mientras el chip duerme (deep sleep del
    chip, regulador, panel apagado).
La corriente media es la carga total del ciclo dividida por T, y la
autonomía, la capacidad aprovechable entre esa corriente. Las
hipótesis van en los argumentos, para que se vean y se cambien.
"""
from __future__ import annotations

from dataclasses import dataclass, field

HORAS_MES = 30 * 24


@dataclass(frozen=True)
class Fase:
    nombre: str
    segundos: float
    ma: float                      # corriente media de la fase

    @property
    def carga(self) -> float:      # mA·s
        return self.segundos * self.ma


@dataclass
class Ciclo:
    periodo_s: float
    fases: list[Fase]
    continuas_ua: dict[str, float] = field(default_factory=dict)
    sueno_ua: dict[str, float] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if self.t_activo >= self.periodo_s:
            raise ValueError("el nodo no llega a dormir: periodo corto")

    @property
    def t_activo(self) -> float:
        return sum(f.segundos for f in self.fases)

    def cargas(self) -> dict[str, float]:
        """mA·s por ciclo de cada partida, en el orden del texto."""
        res = {f.nombre: f.carga for f in self.fases}
        t_sueno = self.periodo_s - self.t_activo
        for k, ua in self.continuas_ua.items():
            res[k] = ua / 1000 * self.periodo_s
        for k, ua in self.sueno_ua.items():
            res[k] = ua / 1000 * t_sueno
        return res

    def carga_total(self) -> float:
        return sum(self.cargas().values())

    def corriente_media_ma(self) -> float:
        return self.carga_total() / self.periodo_s


def autonomia_h(i_media_ma: float, capacidad_mah: float,
                util: float = 0.8, autodescarga_mes: float = 0.0
                ) -> float:
    """Horas hasta agotar la parte útil de la batería. La
    autodescarga (fracción de la capacidad al mes) se trata como una
    corriente equivalente constante."""
    if i_media_ma <= 0:
        raise ValueError("corriente media no positiva")
    i = i_media_ma + autodescarga_mes * capacidad_mah / HORAS_MES
    return capacidad_mah * util / i


def periodo_minimo(fases: list[Fase], continuas_ua: dict,
                   sueno_ua: dict, i_objetivo_ma: float) -> float:
    """Periodo más corto con el que la corriente media no pasa de
    i_objetivo_ma. Despeja T de
    (Qa + Ic·T + Is·(T − ta)) / T = I  →  T = (Qa − Is·ta)/(I − Ic − Is)
    """
    qa = sum(f.carga for f in fases)
    ta = sum(f.segundos for f in fases)
    ic = sum(continuas_ua.values()) / 1000
    i_s = sum(sueno_ua.values()) / 1000
    if i_objetivo_ma <= ic + i_s:
        raise ValueError("ni sin despertar se baja de ese objetivo")
    return (qa - i_s * ta) / (i_objetivo_ma - ic - i_s)
