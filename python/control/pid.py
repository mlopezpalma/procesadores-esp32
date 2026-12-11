"""PID discreto y simulación de lazos con el motor del capítulo 25 (capítulo 26).

Las mismas ecuaciones que la clase Pid de los proyectos 26b y 26c (pid.h):
    P[n] = kp·(b·r[n] − y[n])
    I[n] = I[n−1] + ki·dt·e[n]                       (Euler hacia atrás)
    D[n] = a·D[n−1] − kd·(1 − a)·(y[n] − y[n−1])/dt  (derivada de la medida, filtrada)
           con a = tf/(tf + dt)
    u[n] = sat(P + I + D)
Anti-windup: «condicional» (no integra si la salida está saturada y el error
la empuja más hacia fuera) o «retrocalculo» (I += (dt/tt)·(u_sat − u)).
También está la forma «de velocidad» (incremental), que suma incrementos.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Callable

import numpy as np

from .motor import Motor, Planta


@dataclass
class PID:
    """PID en forma posicional, con derivada filtrada y anti-windup."""
    kp: float
    ki: float
    kd: float
    dt: float
    u_min: float = -math.inf
    u_max: float = math.inf
    tf: float = 0.0              # constante del filtro de la derivada, s (0 = sin filtro)
    antiwindup: str = "condicional"   # "no", "condicional" o "retrocalculo"
    tt: float = 0.0              # constante de retrocálculo, s (0 = usa √(Ti·Td) o Ti)
    b: float = 1.0               # peso de la referencia en la parte P
    integral: float = field(default=0.0, init=False)
    derivada: float = field(default=0.0, init=False)
    y_previa: float | None = field(default=None, init=False)

    def reiniciar(self) -> None:
        self.integral, self.derivada, self.y_previa = 0.0, 0.0, None

    def actualizar(self, r: float, y: float) -> float:
        e = r - y
        p = self.kp * (self.b * r - y)
        if self.y_previa is not None and self.kd:
            a = self.tf / (self.tf + self.dt)
            self.derivada = a * self.derivada - self.kd * (1 - a) * (y - self.y_previa) / self.dt
        self.y_previa = y
        i_nueva = self.integral + self.ki * self.dt * e
        u = p + i_nueva + self.derivada
        u_sat = min(max(u, self.u_min), self.u_max)
        if self.antiwindup == "no":
            self.integral = i_nueva
        elif self.antiwindup == "condicional":
            empuja_fuera = (u > self.u_max and e > 0) or (u < self.u_min and e < 0)
            if not empuja_fuera:
                self.integral = i_nueva
        elif self.antiwindup == "retrocalculo":
            tt = self.tt or (self.kp / self.ki if self.ki else 1.0)
            self.integral = i_nueva + self.dt / tt * (u_sat - u)
        else:
            raise ValueError(self.antiwindup)
        return u_sat


@dataclass
class PIDIncremental:
    """PID en forma de velocidad: u[n] = sat(u[n−1] + Δu[n]).

    Δu = kp·(e[n] − e[n−1]) + ki·dt·e[n] + kd·(e[n] − 2e[n−1] + e[n−2])/dt.
    Como guarda u y no la integral, al saturar deja de acumular sin más.
    """
    kp: float
    ki: float
    kd: float
    dt: float
    u_min: float = -math.inf
    u_max: float = math.inf
    u: float = field(default=0.0, init=False)
    e1: float = field(default=0.0, init=False)
    e2: float = field(default=0.0, init=False)

    def actualizar(self, r: float, y: float) -> float:
        e = r - y
        du = self.kp * (e - self.e1) + self.ki * self.dt * e + self.kd * (e - 2 * self.e1 + self.e2) / self.dt
        self.u = min(max(self.u + du, self.u_min), self.u_max)
        self.e2, self.e1 = self.e1, e
        return self.u


def cuantizar(angulo: float, cuentas_por_vuelta: int | None) -> float:
    """Ángulo que ve un encoder de cuentas_por_vuelta (None = medida ideal)."""
    if not cuentas_por_vuelta:
        return angulo
    paso = 2 * math.pi / cuentas_por_vuelta
    return math.floor(angulo / paso) * paso


def _funcion(x) -> Callable[[float], float]:
    return x if callable(x) else (lambda t, c=float(x): c)


def simular_velocidad(m: Motor, ctrl, ref, t_final: float, dt: float, v_max: float | None = None,
                      cuentas_por_vuelta: int | None = None, ventana: int = 1,
                      tau_carga=0.0, sub: int = 10) -> dict[str, np.ndarray]:
    """Lazo de velocidad del eje de salida.

    Cada dt: se lee el ángulo (cuantizado si hay encoder), se estima la velocidad
    por diferencia sobre `ventana` periodos, el controlador calcula la tensión y
    se aplica durante el periodo siguiente (retención de orden cero). La planta se
    integra con `sub` subpasos por periodo.
    """
    v_max = m.V_nom if v_max is None else v_max
    ref, carga = _funcion(ref), _funcion(tau_carga)
    planta = Planta(m, dt / sub)
    n = int(round(t_final / dt))
    historia = [0.0] * (ventana + 1)
    datos = {c: np.zeros(n) for c in ("t", "r", "w", "w_med", "u", "i")}
    for j in range(n):
        t = j * dt
        historia = historia[1:] + [cuantizar(planta.angulo, cuentas_por_vuelta)]
        w_med = (historia[-1] - historia[0]) / (ventana * dt)
        r = ref(t)
        u = min(max(ctrl.actualizar(r, w_med), -v_max), v_max)
        for c, v in zip(datos, (t, r, planta.velocidad, w_med, u, planta.corriente)):
            datos[c][j] = v
        for _ in range(sub):
            planta.paso(u, carga(t))
    return datos


def simular_posicion(m: Motor, ctrl, ref, t_final: float, dt: float, v_max: float | None = None,
                     cuentas_por_vuelta: int | None = None, tau_carga=0.0, sub: int = 10
                     ) -> dict[str, np.ndarray]:
    """Lazo de posición directo: el PID manda la tensión a partir del ángulo de salida."""
    v_max = m.V_nom if v_max is None else v_max
    ref, carga = _funcion(ref), _funcion(tau_carga)
    planta = Planta(m, dt / sub)
    n = int(round(t_final / dt))
    datos = {c: np.zeros(n) for c in ("t", "r", "theta", "u", "i")}
    for j in range(n):
        t = j * dt
        r = ref(t)
        u = min(max(ctrl.actualizar(r, cuantizar(planta.angulo, cuentas_por_vuelta)), -v_max), v_max)
        for c, v in zip(datos, (t, r, planta.angulo, u, planta.corriente)):
            datos[c][j] = v
        for _ in range(sub):
            planta.paso(u, carga(t))
    return datos


def simular_cascada(m: Motor, c_pos, c_vel, c_cor, ref, t_final: float, dt_cor: float,
                    div_vel: int = 10, div_pos: int = 5, v_max: float | None = None,
                    tau_carga=0.0, sub: int = 10) -> dict[str, np.ndarray]:
    """Cascada posición → velocidad → corriente.

    El lazo de corriente corre cada dt_cor; el de velocidad, cada div_vel periodos
    de corriente, y el de posición, cada div_pos periodos de velocidad. Cada lazo
    entrega la referencia del siguiente, ya limitada por sus u_min y u_max.
    """
    v_max = m.V_nom if v_max is None else v_max
    ref, carga = _funcion(ref), _funcion(tau_carga)
    planta = Planta(m, dt_cor / sub)
    n = int(round(t_final / dt_cor))
    r_vel = r_cor = 0.0
    datos = {c: np.zeros(n) for c in ("t", "r", "theta", "w", "i", "r_vel", "r_cor", "u")}
    for j in range(n):
        t = j * dt_cor
        if j % (div_vel * div_pos) == 0:
            r_vel = c_pos.actualizar(ref(t), planta.angulo)
        if j % div_vel == 0:
            r_cor = c_vel.actualizar(r_vel, planta.velocidad)
        u = min(max(c_cor.actualizar(r_cor, planta.corriente), -v_max), v_max)
        for c, v in zip(datos, (t, ref(t), planta.angulo, planta.velocidad, planta.corriente, r_vel, r_cor, u)):
            datos[c][j] = v
        for _ in range(sub):
            planta.paso(u, carga(t))
    return datos


def metricas(t: np.ndarray, y: np.ndarray, r_final: float, t_escalon: float = 0.0,
             banda: float = 0.02) -> dict[str, float]:
    """Sobreoscilación (%), tiempo de subida 10-90 %, establecimiento (banda) y error final."""
    sel = t >= t_escalon
    t, y = t[sel] - t_escalon, y[sel]
    y0 = y[0]
    salto = r_final - y0
    norm = (y - y0) / salto
    sobre = max(0.0, (norm.max() - 1.0) * 100)
    try:
        t10 = t[np.argmax(norm >= 0.1)]
        t90 = t[np.argmax(norm >= 0.9)]
        subida = float(t90 - t10) if norm.max() >= 0.9 else math.nan
    except ValueError:
        subida = math.nan
    fuera = np.nonzero(np.abs(norm - 1.0) > banda)[0]
    if len(fuera) == 0:
        establecimiento = 0.0
    elif fuera[-1] + 1 >= len(t):
        establecimiento = math.nan      # no llega a entrar en la banda
    else:
        establecimiento = float(t[fuera[-1] + 1])
    n_final = max(1, len(y) // 10)
    error_final = float(r_final - y[-n_final:].mean())
    return {"sobreoscilacion": sobre, "subida": subida, "establecimiento": establecimiento,
            "error_final": error_final}


def polos_lazo_p(m: Motor, kp: float, dt: float, ventana: int = 1, sub: int = 10) -> np.ndarray:
    """Polos del lazo cerrado discreto de velocidad con control P y medida por diferencia.

    Estado z = [i, ω, θ, θ[n−1], …, θ[n−ventana]] (ángulos en el eje del motor); la
    medida es (θ − θ[n−ventana])/(N·ventana·dt). Se quita el polo trivial z = 1, que
    corresponde a desplazar todos los ángulos a la vez (la velocidad no cambia).
    Si los demás tienen módulo < 1, el lazo es estable (sin saturación).
    """
    planta = Planta(m, dt / sub)
    Ad, Bd = planta.Ad, planta.Bd
    A = np.linalg.matrix_power(Ad, sub)
    B = sum(np.linalg.matrix_power(Ad, j) for j in range(sub)) @ Bd[:, 0]
    n = 3 + ventana
    g = kp / (m.N * ventana * dt)
    F = np.zeros((n, n))
    F[:3, :3] = A
    F[:3, 2] -= B * g          # u = −g·(θ − θ[n−ventana]), con r = 0
    F[:3, n - 1] += B * g
    F[3, 2] = 1.0              # θ[n−1] ← θ
    for j in range(4, n):
        F[j, j - 1] = 1.0      # desplaza la historia
    z = np.linalg.eigvals(F)
    return np.delete(z, np.argmin(np.abs(z - 1.0)))


def ganancia_ultima(m: Motor, dt: float, ventana: int = 1) -> tuple[float, float]:
    """Ku y Tu del lazo de velocidad con control P (ensayo de Ziegler y Nichols en el ordenador).

    Ku es la ganancia en la que el polo dominante cruza el círculo unidad; Tu sale del
    ángulo de ese polo: Tu = 2π·dt/|arg z|.
    """
    radio = lambda kp: np.abs(polos_lazo_p(m, kp, dt, ventana)).max()
    lo, hi = 1e-3, 1e-2
    while radio(hi) < 1.0:
        lo, hi = hi, hi * 2
        if hi > 1e6:
            raise RuntimeError("no se encontró ganancia última")
    for _ in range(60):
        mid = math.sqrt(lo * hi)
        lo, hi = (mid, hi) if radio(mid) < 1.0 else (lo, mid)
    ku = math.sqrt(lo * hi)
    z = polos_lazo_p(m, ku, dt, ventana)
    zc = z[np.argmax(np.abs(z))]
    tu = 2 * math.pi * dt / abs(np.angle(zc)) if abs(np.angle(zc)) > 1e-9 else math.inf
    return ku, tu


def ziegler_nichols(ku: float, tu: float, tipo: str = "PID") -> tuple[float, float, float]:
    """Reglas clásicas de la oscilación sostenida → (kp, ki, kd) en forma paralela."""
    if tipo == "P":
        return 0.5 * ku, 0.0, 0.0
    if tipo == "PI":
        kp, ti = 0.45 * ku, tu / 1.2
        return kp, kp / ti, 0.0
    if tipo == "PID":
        kp, ti, td = 0.6 * ku, tu / 2, tu / 8
        return kp, kp / ti, kp * td
    raise ValueError(tipo)
