"""Seguidor de línea: sensores de reflexión infrarroja y control PID (capítulo 29).

Modelo del sensor (hipótesis): cada sensor ilumina una mancha gaussiana de
desviación σ sobre el suelo y mide la fracción de esa mancha que cae en la
línea negra de anchura w. Tras la calibración (blanco = 0, negro = 1):

    s = Φ((w/2 − δ)/σ) − Φ((−w/2 − δ)/σ),   δ = distancia del sensor al eje de la línea

La posición de la línea se estima con el centroide de las lecturas:
    ê = Σ sₖ·pₖ / Σ sₖ   (pₖ = posición lateral del sensor k, positiva a la izquierda)

Control: ω = kp·ê + ki·∫ê dt + kd·dê/dt, con v constante. Linealizando con la
regleta a una distancia d por delante del eje y línea recta:
    ê ≈ −(y + d·θ),  ẏ = v·θ,  θ̇ = ω = kp·ê
    ⇒ s² + kp·d·s + kp·v = 0:  ωn = √(kp·v),  ζ = (d/2)·√(kp/v)
La distancia d hace de derivada: cuanto más adelantada la regleta, más amortiguado.
Es la misma lógica que el proyecto 29b.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field

import numpy as np

from .diferencial import ROBOT_EJEMPLO, Diferencial, avanzar_pose, limitar_ruedas


def _phi(z: float) -> float:
    return 0.5 * (1 + math.erf(z / math.sqrt(2)))


@dataclass(frozen=True)
class Regleta:
    """Regleta de sensores IR (valores de ejemplo, hipótesis del libro)."""
    n: int = 5
    separacion: float = 0.015      # m entre sensores
    adelanto: float = 0.06         # m por delante del eje de las ruedas
    sigma: float = 0.004           # m: radio efectivo de la mancha
    ancho_linea: float = 0.019     # m: cinta aislante habitual
    bits_adc: int = 12
    umbral: float = 0.3            # suma mínima para decir que se ve la línea

    def posiciones(self) -> np.ndarray:
        return (np.arange(self.n) - (self.n - 1) / 2) * self.separacion

    def lectura(self, distancias: np.ndarray) -> np.ndarray:
        w, s = self.ancho_linea / 2, self.sigma
        crudo = np.array([_phi((w - d) / s) - _phi((-w - d) / s) for d in distancias])
        q = 2 ** self.bits_adc - 1
        return np.round(crudo * q) / q

    def estimar(self, lecturas: np.ndarray) -> float | None:
        total = float(lecturas.sum())
        if total < self.umbral:
            return None
        return float((lecturas * self.posiciones()).sum() / total)


def amortiguamiento(kp: float, v: float, d: float) -> tuple[float, float]:
    """ωn (rad/s) y ζ del lazo lineal con control P."""
    return math.sqrt(kp * v), d / 2 * math.sqrt(kp / v)


def kp_critico(v: float, d: float) -> float:
    """kp que da ζ = 1: kp = 4·v/d²."""
    return 4 * v / d ** 2


@dataclass
class LineaCircular:
    """Línea en forma de circunferencia de radio R que pasa por el origen con
    tangente +x (centro en (0, R)); R = inf es la recta y = 0."""
    radio: float = math.inf

    def distancia(self, x: float, y: float) -> float:
        if math.isinf(self.radio):
            return abs(y)
        return abs(math.hypot(x, y - self.radio) - self.radio)


@dataclass
class ControlLinea:
    kp: float
    ki: float = 0.0
    kd: float = 0.0
    dt: float = 0.002
    w_max: float = 6.0
    integral: float = field(default=0.0, init=False)
    previo: float | None = field(default=None, init=False)
    ultimo: float = field(default=0.0, init=False)

    def actualizar(self, e: float | None) -> float:
        if e is None:     # línea perdida: gira hacia el lado en que se vio por última vez
            return math.copysign(self.w_max, self.ultimo if self.ultimo else 1.0)
        self.ultimo = e
        d = 0.0 if self.previo is None else (e - self.previo) / self.dt
        self.previo = e
        w = self.kp * e + self.ki * self.integral + self.kd * d
        if abs(w) < self.w_max:           # integración condicional (anti-windup)
            self.integral += e * self.dt
        return max(-self.w_max, min(self.w_max, w))


def simular_seguidor(ctrl: ControlLinea, v: float, t_final: float, linea: LineaCircular = LineaCircular(),
                     pose0=(0.0, 0.02, 0.0), regleta: Regleta = Regleta(),
                     robot: Diferencial = ROBOT_EJEMPLO) -> dict[str, np.ndarray]:
    """Lazo de seguimiento a 1/ctrl.dt Hz con la cinemática exacta (arcos)."""
    x, y, th = pose0
    n = int(round(t_final / ctrl.dt))
    pos = regleta.posiciones()
    datos = {c: np.zeros(n) for c in ("t", "x", "y", "th", "e_est", "e_real", "w")}
    for j in range(n):
        xs = x + regleta.adelanto * math.cos(th) - pos * math.sin(th)
        ys = y + regleta.adelanto * math.sin(th) + pos * math.cos(th)
        dist = np.array([linea.distancia(a, b) for a, b in zip(xs, ys)])
        e = regleta.estimar(regleta.lectura(dist))
        w = ctrl.actualizar(e)
        vv, w = limitar_ruedas(v, w, robot)
        # Error real: distancia con signo del punto central de la regleta a la línea
        xc, yc = x + regleta.adelanto * math.cos(th), y + regleta.adelanto * math.sin(th)
        if math.isinf(linea.radio):
            e_real = -yc
        else:
            e_real = math.hypot(xc, yc - linea.radio) - linea.radio
        for c, val in zip(datos, (j * ctrl.dt, x, y, th, np.nan if e is None else e, e_real, w)):
            datos[c][j] = val
        x, y, th = avanzar_pose(x, y, th, vv * ctrl.dt, w * ctrl.dt)
    return datos
