"""Brazo robótico de 3 grados de libertad: cinemática y trayectorias (capítulo 31).

Articulaciones: q1 gira la base alrededor del eje vertical; q2 (hombro) y
q3 (codo) giran en el plano vertical que fija q1. Medidas de ejemplo
(hipótesis del libro): d1 = 70 mm de la mesa al hombro, a2 = 100 mm del
hombro al codo y a3 = 120 mm del codo a la punta.

Tabla de Denavit-Hartenberg (convenio clásico):
    i   θᵢ    dᵢ    aᵢ    αᵢ
    1   q1    d1    0     90°
    2   q2    0     a2    0
    3   q3    0     a3    0

Directa (geometría):
    ρ = a2·cos q2 + a3·cos(q2 + q3)      (distancia horizontal al eje de la base)
    x = ρ·cos q1,  y = ρ·sin q1,  z = d1 + a2·sin q2 + a3·sin(q2 + q3)
Inversa:
    q1 = atan2(y, x);  ρ = √(x² + y²);  s = z − d1
    c3 = (ρ² + s² − a2² − a3²)/(2·a2·a3)    (teorema del coseno; |c3| > 1 → inalcanzable)
    q3 = ∓acos(c3)                          (− codo arriba, + codo abajo)
    q2 = atan2(s, ρ) − atan2(a3·sin q3, a2 + a3·cos q3)

Son las mismas fórmulas que brazo.h de los proyectos 31a y 31b; la prueba
tests/test_brazo.py compila brazo.h con g++ y compara los resultados.
"""
from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np


@dataclass(frozen=True)
class Brazo:
    d1: float = 0.070
    a2: float = 0.100
    a3: float = 0.120
    # Límites de cada articulación (rad), los que permite el servo y la mecánica
    q_min: tuple[float, float, float] = (math.radians(-90), math.radians(0), math.radians(-150))
    q_max: tuple[float, float, float] = (math.radians(90), math.radians(180), math.radians(0))

    def dh(self) -> list[tuple[float, float, float]]:
        """(d, a, α) de cada fila; θ es la variable articular."""
        return [(self.d1, 0.0, math.pi / 2), (0.0, self.a2, 0.0), (0.0, self.a3, 0.0)]


BRAZO_EJEMPLO = Brazo()


class Inalcanzable(ValueError):
    """El punto está fuera del espacio de trabajo o exige salirse de los límites."""


def matriz_dh(theta: float, d: float, a: float, alfa: float) -> np.ndarray:
    """Transformación homogénea de una fila DH: Rot_z(θ)·Tras_z(d)·Tras_x(a)·Rot_x(α)."""
    ct, st, ca, sa = math.cos(theta), math.sin(theta), math.cos(alfa), math.sin(alfa)
    return np.array([[ct, -st * ca, st * sa, a * ct],
                     [st, ct * ca, -ct * sa, a * st],
                     [0.0, sa, ca, d],
                     [0.0, 0.0, 0.0, 1.0]])


def directa_dh(q, b: Brazo = BRAZO_EJEMPLO) -> np.ndarray:
    """Posición de la punta multiplicando las tres matrices DH."""
    T = np.eye(4)
    for qi, (d, a, alfa) in zip(q, b.dh()):
        T = T @ matriz_dh(qi, d, a, alfa)
    return T[:3, 3]


def directa(q, b: Brazo = BRAZO_EJEMPLO) -> tuple[float, float, float]:
    """Posición de la punta (x, y, z) con la geometría del plano del brazo."""
    q1, q2, q3 = q
    rho = b.a2 * math.cos(q2) + b.a3 * math.cos(q2 + q3)
    z = b.d1 + b.a2 * math.sin(q2) + b.a3 * math.sin(q2 + q3)
    return rho * math.cos(q1), rho * math.sin(q1), z


def dentro_de_limites(q, b: Brazo = BRAZO_EJEMPLO, holgura: float = 1e-9) -> bool:
    return all(lo - holgura <= qi <= hi + holgura for qi, lo, hi in zip(q, b.q_min, b.q_max))


def inversa(p, b: Brazo = BRAZO_EJEMPLO, codo_arriba: bool = True,
            comprobar_limites: bool = True) -> tuple[float, float, float]:
    """Ángulos (q1, q2, q3) que llevan la punta a p = (x, y, z). Lanza Inalcanzable."""
    x, y, z = p
    rho = math.hypot(x, y)
    s = z - b.d1
    c3 = (rho * rho + s * s - b.a2 ** 2 - b.a3 ** 2) / (2 * b.a2 * b.a3)
    if c3 > 1.0 + 1e-12 or c3 < -1.0 - 1e-12:
        raise Inalcanzable(f"fuera del alcance: distancia {math.hypot(rho, s):.4f} m al hombro")
    c3 = max(-1.0, min(1.0, c3))
    q3 = -math.acos(c3) if codo_arriba else math.acos(c3)
    q2 = math.atan2(s, rho) - math.atan2(b.a3 * math.sin(q3), b.a2 + b.a3 * math.cos(q3))
    q1 = math.atan2(y, x) if rho > 1e-12 else 0.0
    q = (q1, q2, q3)
    if comprobar_limites and not dentro_de_limites(q, b):
        raise Inalcanzable("la solución se sale de los límites de las articulaciones: "
                           + ", ".join(f"{math.degrees(v):.1f}°" for v in q))
    return q


def jacobiano(q, b: Brazo = BRAZO_EJEMPLO) -> np.ndarray:
    """J = ∂(x, y, z)/∂(q1, q2, q3). det J = −a2·a3·ρ·sin q3 (singular con el brazo
    estirado o doblado, q3 = 0 o π, y con la punta sobre el eje de la base, ρ = 0)."""
    q1, q2, q3 = q
    rho = b.a2 * math.cos(q2) + b.a3 * math.cos(q2 + q3)
    drho2 = -b.a2 * math.sin(q2) - b.a3 * math.sin(q2 + q3)
    drho3 = -b.a3 * math.sin(q2 + q3)
    dz2 = b.a2 * math.cos(q2) + b.a3 * math.cos(q2 + q3)
    dz3 = b.a3 * math.cos(q2 + q3)
    c1, s1 = math.cos(q1), math.sin(q1)
    return np.array([[-rho * s1, drho2 * c1, drho3 * c1],
                     [rho * c1, drho2 * s1, drho3 * s1],
                     [0.0, dz2, dz3]])


def espacio_de_trabajo(b: Brazo = BRAZO_EJEMPLO, n: int = 181) -> tuple[np.ndarray, np.ndarray]:
    """Puntos (ρ, z) alcanzables en el plano del brazo, barriendo q2 y q3 dentro de sus límites."""
    q2 = np.linspace(b.q_min[1], b.q_max[1], n)
    q3 = np.linspace(b.q_min[2], b.q_max[2], n)
    Q2, Q3 = np.meshgrid(q2, q3)
    rho = b.a2 * np.cos(Q2) + b.a3 * np.cos(Q2 + Q3)
    z = b.d1 + b.a2 * np.sin(Q2) + b.a3 * np.sin(Q2 + Q3)
    return rho.ravel(), z.ravel()


# ---------------------------------------------------------------------------
# Trayectorias
# ---------------------------------------------------------------------------

def quintica(s: float) -> float:
    """Perfil 10s³ − 15s⁴ + 6s⁵: va de 0 a 1 con velocidad y aceleración nulas en los extremos."""
    s = max(0.0, min(1.0, s))
    return s ** 3 * (10 - 15 * s + 6 * s * s)


def velocidad_maxima_quintica(distancia: float, duracion: float) -> float:
    """El pico de velocidad de la quíntica está en s = ½ y vale 15/8 de la media."""
    return 15 / 8 * distancia / duracion


def tray_articular(q0, q1, duracion: float, dt: float) -> np.ndarray:
    """Interpolación en el espacio articular: cada ángulo sigue la quíntica.

    La punta NO va en línea recta, pero cada servo arranca y para con suavidad
    y todos llegan a la vez."""
    n = max(1, int(round(duracion / dt)))
    q0, q1 = np.asarray(q0, float), np.asarray(q1, float)
    return np.array([q0 + (q1 - q0) * quintica(j / n) for j in range(n + 1)])


def tray_cartesiana(p0, p1, duracion: float, dt: float, b: Brazo = BRAZO_EJEMPLO,
                    codo_arriba: bool = True) -> np.ndarray:
    """La punta va en línea recta de p0 a p1 con perfil quíntico; la inversa en cada punto.

    Lanza Inalcanzable si algún punto intermedio no se puede alcanzar."""
    n = max(1, int(round(duracion / dt)))
    p0, p1 = np.asarray(p0, float), np.asarray(p1, float)
    return np.array([inversa(tuple(p0 + (p1 - p0) * quintica(j / n)), b, codo_arriba)
                     for j in range(n + 1)])


# ---------------------------------------------------------------------------
# Servos: de ángulo articular a ancho de pulso
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class Servo:
    """Servo de modelismo: el ancho de pulso va de us_min (0°) a us_max (180°).
    q_servo = signo·q + cero: cómo está montado en la articulación."""
    us_min: float = 500.0
    us_max: float = 2400.0
    cero: float = math.radians(90)
    signo: float = 1.0

    def pulso(self, q: float) -> float:
        a = self.signo * q + self.cero
        a = max(0.0, min(math.pi, a))
        return self.us_min + (self.us_max - self.us_min) * a / math.pi


SERVOS_EJEMPLO = (Servo(cero=math.radians(90)),     # base: 0 rad = servo a 90°
                  Servo(cero=0.0),                    # hombro: 0 rad = brazo horizontal = servo a 0°
                  Servo(cero=math.radians(150), signo=1.0))  # codo: −150…0 rad → servo 0…150°


def pulsos(q, servos=SERVOS_EJEMPLO) -> tuple[float, float, float]:
    return tuple(s.pulso(qi) for s, qi in zip(servos, q))


def par_gravedad_hombro(q, b: Brazo = BRAZO_EJEMPLO, m2: float = 0.020, m3: float = 0.030,
                        m_carga: float = 0.050, m_codo: float = 0.055, g: float = 9.81) -> float:
    """Par (N·m) que la gravedad hace sobre el hombro. Hipótesis: los eslabones son
    barras uniformes (masa en su centro), el servo del codo es una masa puntual en
    el codo y la carga está en la punta. Solo cuentan los brazos de palanca horizontales."""
    _, q2, q3 = q
    x_c2 = b.a2 / 2 * math.cos(q2)
    x_codo = b.a2 * math.cos(q2)
    x_c3 = x_codo + b.a3 / 2 * math.cos(q2 + q3)
    x_punta = x_codo + b.a3 * math.cos(q2 + q3)
    return g * (m2 * x_c2 + m_codo * x_codo + m3 * x_c3 + m_carga * x_punta)
