"""Dibuja una ruta (lista de (lat, lon)) en un mapa HTML con folium."""
from __future__ import annotations

import folium

from .geo import longitud_ruta


def dibujar(puntos, salida="ruta.html", centro_valla=None, radio=None):
    if not puntos:
        raise ValueError("ruta vacía")
    m = folium.Map(location=puntos[0], zoom_start=16)
    folium.PolyLine(puntos, weight=4).add_to(m)
    folium.Marker(puntos[0], tooltip="salida").add_to(m)
    folium.Marker(puntos[-1], tooltip="llegada").add_to(m)
    if centro_valla is not None and radio:
        folium.Circle(centro_valla, radius=radio, fill=False,
                      tooltip=f"geovalla {radio:.0f} m").add_to(m)
    m.fit_bounds([min(puntos), max(puntos)])
    m.save(str(salida))
    return longitud_ruta(puntos)
