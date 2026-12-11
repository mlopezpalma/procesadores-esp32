"""Cinemática de un robot diferencial y odometría por encoders (capítulo 29).

Convenios: pose (x, y, θ) en el suelo, θ medido desde el eje x, positivo
hacia la izquierda (antihorario). v es la velocidad lineal del punto medio
entre ruedas y ω la velocidad de giro del cuerpo. ωi y ωd son las
velocidades de las ruedas izquierda y derecha (rad/s), r su radio y b la
vía (distancia entre los puntos de apoyo de las ruedas).

    v = r·(ωd + ωi)/2          ω = r·(ωd − ωi)/b          (directa)
    ωi = (v − ω·b/2)/r         ωd = (v + ω·b/2)/r          (inversa)

Son las mismas fórmulas que cinematica.h del proyecto 29a.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field


@dataclass(frozen=True)
class Diferencial:
    """Geometría del robot (SI). Los valores de ROBOT_EJEMPLO son una hipótesis del libro."""
    radio: float = 0.0325          # m: rueda de 65 mm de diámetro
    via: float = 0.150             # m: distancia entre ruedas
    cuentas_vuelta: int = 1320     # cuentas por vuelta de rueda (encoder del capítulo 26)
    w_rueda_max: float = 19.9      # rad/s: tope del motorreductor a 12 V (capítulo 26)


ROBOT_EJEMPLO = Diferencial()


def ruedas_desde_cuerpo(v: float, w: float, rb: Diferencial = ROBOT_EJEMPLO) -> tuple[float, float]:
    """Cinemática inversa: (v, ω) del cuerpo → (ωi, ωd) de las ruedas, en rad/s."""
    return (v - w * rb.via / 2) / rb.radio, (v + w * rb.via / 2) / rb.radio


def cuerpo_desde_ruedas(wi: float, wd: float, rb: Diferencial = ROBOT_EJEMPLO) -> tuple[float, float]:
    """Cinemática directa: (ωi, ωd) → (v, ω)."""
    return rb.radio * (wd + wi) / 2, rb.radio * (wd - wi) / rb.via


def limitar_ruedas(v: float, w: float, rb: Diferencial = ROBOT_EJEMPLO) -> tuple[float, float]:
    """Escala (v, ω) a la vez si alguna rueda pasaría de su tope.

    Escalar las dos por el mismo factor conserva la curvatura ω/v, es decir,
    la forma de la trayectoria: el robot va más despacio por el mismo camino.
    """
    wi, wd = ruedas_desde_cuerpo(v, w, rb)
    mayor = max(abs(wi), abs(wd))
    if mayor <= rb.w_rueda_max:
        return v, w
    f = rb.w_rueda_max / mayor
    return v * f, w * f


def avanzar_pose(x: float, y: float, th: float, ds: float, dth: float,
                 metodo: str = "arco") -> tuple[float, float, float]:
    """Nueva pose tras recorrer ds metros girando dth radianes.

    «arco»:  exacto si en el intervalo v y ω fueron constantes (el robot
             recorre un arco de circunferencia). La cuerda mide
             ds·sin(dth/2)/(dth/2) y apunta en la dirección media θ + dth/2.
    «medio»: aproxima la cuerda por ds en la dirección media (Runge-Kutta 2).
    «euler»: avanza ds en la dirección inicial θ (el más sencillo y el peor).
    """
    if metodo == "euler":
        return x + ds * math.cos(th), y + ds * math.sin(th), th + dth
    if metodo == "medio":
        f = 1.0
    elif metodo == "arco":
        mitad = dth / 2
        f = 1.0 - mitad * mitad / 6 if abs(mitad) < 1e-6 else math.sin(mitad) / mitad
    else:
        raise ValueError(metodo)
    a = th + dth / 2
    return x + ds * f * math.cos(a), y + ds * f * math.sin(a), th + dth


def normalizar(a: float) -> float:
    """Ángulo en (−π, π]."""
    return math.atan2(math.sin(a), math.cos(a))


@dataclass
class Odometria:
    """Pose estimada a partir de las cuentas de los dos encoders.

    En cada llamada recibe el incremento de cuentas de cada rueda desde la
    anterior. La rueda izquierda recorre dsi = 2π·r·Δci/CPR y la derecha
    dsd; el centro avanza ds = (dsi + dsd)/2 y el cuerpo gira dth = (dsd − dsi)/b.
    `radio_i`, `radio_d` y `via` son los que CREE el programa: si no son los
    reales, la odometría se equivoca de forma sistemática.
    """
    radio_i: float = ROBOT_EJEMPLO.radio
    radio_d: float = ROBOT_EJEMPLO.radio
    via: float = ROBOT_EJEMPLO.via
    cuentas_vuelta: int = ROBOT_EJEMPLO.cuentas_vuelta
    metodo: str = "arco"
    x: float = field(default=0.0)
    y: float = field(default=0.0)
    th: float = field(default=0.0)
    recorrido: float = field(default=0.0)

    def actualizar(self, dci: float, dcd: float) -> tuple[float, float, float]:
        k = 2 * math.pi / self.cuentas_vuelta
        dsi, dsd = k * self.radio_i * dci, k * self.radio_d * dcd
        ds, dth = (dsi + dsd) / 2, (dsd - dsi) / self.via
        self.x, self.y, self.th = avanzar_pose(self.x, self.y, self.th, ds, dth, self.metodo)
        self.recorrido += abs(ds)
        return self.x, self.y, self.th

    @property
    def pose(self) -> tuple[float, float, float]:
        return self.x, self.y, self.th
