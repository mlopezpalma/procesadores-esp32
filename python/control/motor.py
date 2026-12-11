"""Modelo de un motor de corriente continua con escobillas (capítulo 25).

Ecuaciones (eje del motor, sin reductora):
    L·di/dt = v − R·i − k·ω          (malla eléctrica)
    J·dω/dt = k·i − b·ω − τc          (eje: par motor, rozamiento viscoso, carga)
    dθ/dt   = ω

El sistema es lineal, así que se integra de forma exacta con la
exponencial de la matriz y entrada constante en cada paso (retención de
orden cero, la misma hipótesis que un PWM promediado o un lazo digital).
Para el PWM real, con rueda libre por los diodos, hay una función aparte.

Los parámetros de MOTOR_EJEMPLO son una HIPÓTESIS del libro, del orden de
un motorreductor de 12 V y 37 mm; los tuyos se miden como explica el
capítulo 25.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np


@dataclass(frozen=True)
class Motor:
    """Parámetros de un motor de continua (SI)."""
    R: float          # resistencia del bobinado, Ω
    L: float          # inductancia del bobinado, H
    k: float          # constante de par = constante de f.c.e.m., N·m/A = V·s/rad
    J: float          # inercia en el eje del motor, kg·m²
    b: float          # rozamiento viscoso, N·m·s/rad
    N: float = 1.0    # relación de la reductora (vueltas del motor por vuelta de salida)
    V_nom: float = 12.0  # tensión nominal, V


MOTOR_EJEMPLO = Motor(R=2.0, L=1.5e-3, k=0.02, J=2.0e-6, b=1.0e-6, N=30.0, V_nom=12.0)


def matrices(m: Motor) -> tuple[np.ndarray, np.ndarray]:
    """A y B del modelo de estado x = [i, ω, θ], u = [v, τc]."""
    A = np.array([[-m.R / m.L, -m.k / m.L, 0.0],
                  [m.k / m.J, -m.b / m.J, 0.0],
                  [0.0, 1.0, 0.0]])
    B = np.array([[1.0 / m.L, 0.0],
                  [0.0, -1.0 / m.J],
                  [0.0, 0.0]])
    return A, B


def expm(M: np.ndarray) -> np.ndarray:
    """Exponencial de una matriz por escalado y cuadrado con serie de Taylor (sin SciPy)."""
    norma = np.linalg.norm(M, ord=np.inf)
    s = max(0, int(np.ceil(np.log2(norma))) + 1) if norma > 0.5 else 0
    X = M / (2 ** s)
    E = np.eye(M.shape[0])
    termino = np.eye(M.shape[0])
    for n in range(1, 30):
        termino = termino @ X / n
        E = E + termino
    for _ in range(s):
        E = E @ E
    return E


def discretizar(m: Motor, dt: float) -> tuple[np.ndarray, np.ndarray]:
    """Ad, Bd exactos con entrada constante durante dt: x[n+1] = Ad·x[n] + Bd·u[n]."""
    A, B = matrices(m)
    M = np.zeros((5, 5))
    M[:3, :3], M[:3, 3:] = A, B
    E = expm(M * dt)
    return E[:3, :3], E[:3, 3:]


def regimen_permanente(m: Motor, v: float, tau_carga: float = 0.0) -> tuple[float, float]:
    """Corriente y velocidad finales con tensión v y par de carga constantes.

    De di/dt = 0 y dω/dt = 0:  ω = (k·v − R·τc)/(k² + R·b),  i = (b·ω + τc)/k.
    """
    w = (m.k * v - m.R * tau_carga) / (m.k ** 2 + m.R * m.b)
    i = (m.b * w + tau_carga) / m.k
    return i, w


def polos(m: Motor) -> np.ndarray:
    """Polos (autovalores) de la parte eléctrica y mecánica, en 1/s."""
    A, _ = matrices(m)
    return np.sort(np.linalg.eigvals(A[:2, :2]).real)


def constantes_tiempo(m: Motor) -> dict[str, float]:
    """Constante eléctrica L/R, mecánica J·R/(k² + R·b) y las exactas (−1/polo)."""
    p = polos(m)
    return {"tau_e": m.L / m.R,
            "tau_m": m.J * m.R / (m.k ** 2 + m.R * m.b),
            "tau_rapida": -1.0 / p[0],
            "tau_lenta": -1.0 / p[1]}


def respuesta_escalon(m: Motor, v: float, t: np.ndarray, tau_carga: float = 0.0
                      ) -> tuple[np.ndarray, np.ndarray]:
    """Solución analítica i(t), ω(t) desde el reposo con un escalón de v voltios.

    x(t) = x∞ + V·exp(Λ·t)·V⁻¹·(x0 − x∞), con Λ y V los autovalores y autovectores
    de la parte (i, ω) de A.
    """
    A, _ = matrices(m)
    A2 = A[:2, :2]
    lam, V = np.linalg.eig(A2)
    xinf = np.array(regimen_permanente(m, v, tau_carga))
    c = np.linalg.solve(V, -xinf)            # x0 = 0
    t = np.asarray(t, dtype=float)
    x = xinf[:, None] + (V @ (c[:, None] * np.exp(np.outer(lam, t)))).real
    return x[0], x[1]


def simular(m: Motor, v, dt: float, n: int, tau_carga=0.0, x0=None) -> dict[str, np.ndarray]:
    """Integra n pasos de dt con entrada constante en cada paso.

    v y tau_carga pueden ser números, listas de n valores o funciones de t.
    Devuelve t, i, w (rad/s en el eje del motor) y theta (rad en el eje del motor).
    """
    Ad, Bd = discretizar(m, dt)
    x = np.zeros(3) if x0 is None else np.array(x0, dtype=float)
    t = np.arange(n + 1) * dt
    X = np.zeros((n + 1, 3))
    X[0] = x

    def valor(u, j):
        if callable(u):
            return float(u(t[j]))
        if np.ndim(u):
            return float(u[j])
        return float(u)

    for j in range(n):
        x = Ad @ x + Bd @ np.array([valor(v, j), valor(tau_carga, j)])
        X[j + 1] = x
    return {"t": t, "i": X[:, 0], "w": X[:, 1], "theta": X[:, 2]}


class Planta:
    """Motor paso a paso en el tiempo, para cerrar lazos de control en simulación.

    Mide en el eje de SALIDA (tras la reductora): velocidad en rad/s y ángulo en rad.
    """

    def __init__(self, m: Motor, dt: float, x0=None):
        self.m, self.dt = m, dt
        self.Ad, self.Bd = discretizar(m, dt)
        self.x = np.zeros(3) if x0 is None else np.array(x0, dtype=float)

    def paso(self, v: float, tau_carga_salida: float = 0.0) -> None:
        """Aplica v voltios durante dt. El par de carga se da en el eje de salida."""
        self.x = self.Ad @ self.x + self.Bd @ np.array([v, tau_carga_salida / self.m.N])

    @property
    def corriente(self) -> float:
        return float(self.x[0])

    @property
    def velocidad(self) -> float:
        return float(self.x[1] / self.m.N)

    @property
    def angulo(self) -> float:
        return float(self.x[2] / self.m.N)


def rizado_corriente(m: Motor, V: float, D: float, f_pwm: float) -> float:
    """Rizado pico a pico de la corriente con PWM entre V y 0 (frenado en la parte baja).

    Hipótesis: periodo mucho menor que L/R, así que la corriente cambia casi en
    rectas; en régimen la f.c.e.m. vale D·V y en la fase activa la bobina ve
    V − D·V durante D·T: ΔI = V·D·(1 − D)/(L·f).
    """
    return V * D * (1 - D) / (m.L * f_pwm)


def simular_pwm(m: Motor, V: float, D: float, f_pwm: float, t_final: float,
                modo: str = "freno", sub: int = 100, tau_carga: float = 0.0) -> dict[str, np.ndarray]:
    """PWM conmutado de verdad, con dos formas de pasar la parte apagada del periodo.

    modo="freno":        en la parte apagada el puente cortocircuita el motor (v = 0).
                         Es el «decaimiento lento» de los controladores DRV8833 y TB6612.
    modo="rueda_libre":  el puente se abre; la corriente vuelve a la fuente por los diodos
                         (v = −V mientras i > 0) y, si llega a cero, se queda en cero
                         (conducción discontinua). Es el «decaimiento rápido».
    Diodos ideales (caída nula): es una hipótesis que exagera poco el efecto.
    """
    T = 1.0 / f_pwm
    dt = T / sub
    n = int(round(t_final / dt))
    Ad, Bd = discretizar(m, dt)
    x = np.zeros(3)
    t = np.arange(n + 1) * dt
    X = np.zeros((n + 1, 3))
    pasos_on = int(round(D * sub))      # el ciclo se redondea a 1/sub
    for j in range(n):
        encendido = (j % sub) < pasos_on
        if encendido:
            x = Ad @ x + Bd @ np.array([V, tau_carga])
        elif modo == "freno":
            x = Ad @ x + Bd @ np.array([0.0, tau_carga])
        elif modo == "rueda_libre":
            if x[0] > 0:
                x = Ad @ x + Bd @ np.array([-V, tau_carga])
                if x[0] < 0:
                    x[0] = 0.0
            else:   # sin corriente: el eje gira libre (solo rozamiento y carga)
                w = x[1] + dt * (-m.b * x[1] - tau_carga) / m.J
                x = np.array([0.0, w, x[2] + dt * x[1]])
        else:
            raise ValueError(f"modo desconocido: {modo}")
        X[j + 1] = x
    return {"t": t, "i": X[:, 0], "w": X[:, 1], "theta": X[:, 2]}


def rpm(w: float) -> float:
    """rad/s → revoluciones por minuto."""
    return w * 60.0 / (2 * np.pi)
