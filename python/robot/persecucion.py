"""Navegación por puntos con persecución pura (*pure pursuit*) (capítulo 29).

Idea (Coulter, 1992): el robot elige en el camino un punto objetivo a una
distancia L por delante (la distancia de anticipación) y calcula el arco
de circunferencia que pasa por su posición, es tangente a su rumbo actual
y llega a ese punto. Si el objetivo está a una distancia lateral yr en el
sistema del robot y a una distancia total Ld, la curvatura del arco es

    κ = 2·yr / Ld²        y la orden de giro, ω = v·κ.

Es la misma lógica que persecucion.h del proyecto 29a.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field

from .diferencial import ROBOT_EJEMPLO, Diferencial, limitar_ruedas


def curvatura(pose: tuple[float, float, float], objetivo: tuple[float, float]) -> tuple[float, float, float]:
    """Curvatura del arco hacia el objetivo y su posición (xr, yr) en el sistema del robot."""
    x, y, th = pose
    dx, dy = objetivo[0] - x, objetivo[1] - y
    xr = math.cos(th) * dx + math.sin(th) * dy
    yr = -math.sin(th) * dx + math.cos(th) * dy
    d2 = dx * dx + dy * dy
    return (2 * yr / d2 if d2 > 1e-12 else 0.0), xr, yr


def _corte_circulo_segmento(cx, cy, L, ax, ay, bx, by) -> float | None:
    """Mayor parámetro u ∈ [0, 1] en que el segmento A→B corta la circunferencia (c, L)."""
    dx, dy = bx - ax, by - ay
    fx, fy = ax - cx, ay - cy
    a = dx * dx + dy * dy
    if a < 1e-12:
        return None
    b = 2 * (fx * dx + fy * dy)
    c = fx * fx + fy * fy - L * L
    disc = b * b - 4 * a * c
    if disc < 0:
        return None
    raiz = math.sqrt(disc)
    for u in ((-b + raiz) / (2 * a), (-b - raiz) / (2 * a)):
        if 0.0 <= u <= 1.0:
            return u
    return None


@dataclass
class PurePursuit:
    """Sigue una lista de puntos (x, y) en metros."""
    puntos: list[tuple[float, float]]
    anticipacion: float = 0.25     # L, m
    v_crucero: float = 0.20        # m/s
    w_max: float = 3.0             # rad/s
    tolerancia: float = 0.03       # m: distancia al último punto para darlo por alcanzado
    robot: Diferencial = ROBOT_EJEMPLO
    tramo: int = field(default=0)  # segmento actual (nunca retrocede)

    def objetivo(self, x: float, y: float) -> tuple[float, float]:
        L = self.anticipacion
        fin = self.puntos[-1]
        ultimo = self.tramo == len(self.puntos) - 2
        if ultimo and math.hypot(fin[0] - x, fin[1] - y) <= L:
            return fin
        # Se mira el tramo actual y el siguiente, y gana el corte más avanzado
        encontrado = None
        for i in range(self.tramo, min(self.tramo + 2, len(self.puntos) - 1)):
            (ax, ay), (bx, by) = self.puntos[i], self.puntos[i + 1]
            u = _corte_circulo_segmento(x, y, L, ax, ay, bx, by)
            if u is not None:
                encontrado = (i, ax + u * (bx - ax), ay + u * (by - ay))
        if encontrado:
            self.tramo = encontrado[0]
            return encontrado[1], encontrado[2]
        # Lejos del camino: el punto del tramo actual más cercano al robot
        (ax, ay), (bx, by) = self.puntos[self.tramo], self.puntos[self.tramo + 1]
        dx, dy = bx - ax, by - ay
        u = max(0.0, min(1.0, ((x - ax) * dx + (y - ay) * dy) / (dx * dx + dy * dy)))
        return ax + u * dx, ay + u * dy

    def paso(self, pose: tuple[float, float, float]) -> tuple[float, float, bool]:
        x, y, _ = pose
        fin = self.puntos[-1]
        objetivo = self.objetivo(x, y)
        ultimo = self.tramo == len(self.puntos) - 2
        distancia_fin = math.hypot(fin[0] - x, fin[1] - y) if ultimo else math.inf
        if distancia_fin < self.tolerancia:
            return 0.0, 0.0, True
        k, xr, yr = curvatura(pose, objetivo)
        if xr < 0:   # objetivo detrás: girar en el sitio hacia él
            return 0.0, math.copysign(self.w_max, yr if yr else 1.0), False
        # Frena al acercarse al final: v proporcional a la distancia restante
        v = self.v_crucero * min(1.0, distancia_fin / self.anticipacion)
        v = max(v, 0.25 * self.v_crucero)
        w = max(-self.w_max, min(self.w_max, v * k))
        if abs(v * k) > self.w_max:     # conserva la curvatura bajando v
            v = self.w_max / abs(k)
        v, w = limitar_ruedas(v, w, self.robot)
        return v, w, False


def error_lateral(puntos: list[tuple[float, float]], x: float, y: float) -> float:
    """Distancia mínima del punto (x, y) al camino poligonal."""
    mejor = math.inf
    for (ax, ay), (bx, by) in zip(puntos[:-1], puntos[1:]):
        dx, dy = bx - ax, by - ay
        u = max(0.0, min(1.0, ((x - ax) * dx + (y - ay) * dy) / (dx * dx + dy * dy)))
        mejor = min(mejor, math.hypot(ax + u * dx - x, ay + u * dy - y))
    return mejor
