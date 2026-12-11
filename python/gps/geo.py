"""Distancia, rumbo y geovalla sobre una Tierra esférica.

La fórmula del haversine es exacta en la esfera y numéricamente
estable para distancias cortas (no resta cosenos casi iguales). Con el
radio medio de 6 371 km, el error frente al elipsoide WGS-84 es del
orden del 0,5 %.
"""
from __future__ import annotations

import math

RADIO_TIERRA_M = 6_371_000.0


def distancia_haversine(lat1, lon1, lat2, lon2, r=RADIO_TIERRA_M):
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp, dl = p2 - p1, math.radians(lon2 - lon1)
    h = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.asin(min(1.0, math.sqrt(h)))


def rumbo_inicial(lat1, lon1, lat2, lon2):
    """Grados desde el norte geográfico, de 0 a 360."""
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dl = math.radians(lon2 - lon1)
    y = math.sin(dl) * math.cos(p2)
    x = math.cos(p1) * math.sin(p2) - math.sin(p1) * math.cos(p2) * math.cos(dl)
    return (math.degrees(math.atan2(y, x)) + 360) % 360


def geovalla(puntos, centro, radio, histeresis=0.0):
    """Recorre (lat, lon) y devuelve [(índice, 'salida'|'entrada')].

    Sale al pasar de radio + histeresis y entra al bajar de radio,
    igual que el proyecto 23b."""
    dentro, eventos = True, []
    for i, (la, lo) in enumerate(puntos):
        d = distancia_haversine(centro[0], centro[1], la, lo)
        if dentro and d > radio + histeresis:
            dentro = False
            eventos.append((i, "salida"))
        elif not dentro and d < radio:
            dentro = True
            eventos.append((i, "entrada"))
    return eventos


def longitud_ruta(puntos):
    return sum(distancia_haversine(*a, *b) for a, b in zip(puntos, puntos[1:]))
