"""Geovallas del rastreador (capítulo 78): círculo con histéresis y polígono.

Para distancias de unos kilómetros basta la aproximación equirectangular:
alrededor de un punto de referencia (φ₀, λ₀), la Tierra es un plano con
    x = R·Δλ·cos φ₀ (este)     y = R·Δφ (norte)
Es lo que calcula geovalla.h en el nodo, sin trigonometría en cada punto
salvo un coseno al fijar la valla. Frente al haversine (gps/geo.py) el error
relativo crece con el cuadrado de la distancia; a 1 km es del orden de 10⁻⁵.

El círculo tiene histéresis: se sale al pasar de radio + histeresis y se
entra al bajar de radio, igual que gps.geo.geovalla (proyecto 23b).
El polígono (solo en el servidor y la web) usa el cruce de rayos: un punto
está dentro si una semirrecta desde él corta un número impar de lados.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field

R_TIERRA = 6_371_000.0


def local(lat0: float, lon0: float, lat: float, lon: float) -> tuple[float, float]:
    """(x este, y norte) en metros respecto a (lat0, lon0)."""
    x = R_TIERRA * math.radians(lon - lon0) * math.cos(math.radians(lat0))
    y = R_TIERRA * math.radians(lat - lat0)
    return x, y


def distancia_local(lat0, lon0, lat, lon) -> float:
    return math.hypot(*local(lat0, lon0, lat, lon))


@dataclass
class Circulo:
    lat: float
    lon: float
    radio: float                 # m
    histeresis: float = 20.0     # m
    fuera: bool = False

    def actualizar(self, lat: float, lon: float) -> str | None:
        """Devuelve 'salida', 'entrada' o None."""
        d = distancia_local(self.lat, self.lon, lat, lon)
        if not self.fuera and d > self.radio + self.histeresis:
            self.fuera = True
            return "salida"
        if self.fuera and d < self.radio:
            self.fuera = False
            return "entrada"
        return None


def dentro_poligono(vertices: list[tuple[float, float]], lat: float, lon: float) -> bool:
    """Cruce de rayos en coordenadas locales; vertices = [(lat, lon), …] sin repetir el primero."""
    lat0, lon0 = vertices[0]
    px, py = local(lat0, lon0, lat, lon)
    pts = [local(lat0, lon0, a, b) for a, b in vertices]
    dentro = False
    for (x1, y1), (x2, y2) in zip(pts, pts[1:] + pts[:1]):
        if (y1 > py) != (y2 > py):
            x_corte = x1 + (py - y1) * (x2 - x1) / (y2 - y1)
            if px < x_corte:
                dentro = not dentro
    return dentro


@dataclass
class Poligono:
    vertices: list
    fuera: bool = False

    def actualizar(self, lat: float, lon: float) -> str | None:
        f = not dentro_poligono(self.vertices, lat, lon)
        if f != self.fuera:
            self.fuera = f
            return "salida" if f else "entrada"
        return None
