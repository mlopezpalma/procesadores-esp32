"""Rutas GPX 1.1 (las del proyecto 23c): leer y escribir."""
from __future__ import annotations

import xml.etree.ElementTree as ET
from datetime import datetime

NS = {"g": "http://www.topografix.com/GPX/1/1"}


def leer_gpx(ruta) -> list[dict]:
    raiz = ET.parse(ruta).getroot()
    puntos = []
    for p in raiz.iterfind(".//g:trkpt", NS):
        ele = p.find("g:ele", NS)
        t = p.find("g:time", NS)
        puntos.append({"lat": float(p.get("lat")), "lon": float(p.get("lon")),
                       "ele": float(ele.text) if ele is not None else None,
                       "hora": datetime.fromisoformat(t.text.replace("Z", "+00:00"))
                       if t is not None else None})
    return puntos


def escribir_gpx(ruta, fijos, nombre="Ruta") -> None:
    lineas = ['<?xml version="1.0" encoding="UTF-8"?>',
              '<gpx version="1.1" creator="Libro ESP32" '
              'xmlns="http://www.topografix.com/GPX/1/1">',
              f"<trk><name>{nombre}</name><trkseg>"]
    for f in fijos:
        extra = f"<ele>{f.alt:.1f}</ele>" if f.alt is not None else ""
        if f.hora is not None:
            extra += f"<time>{f.hora.strftime('%Y-%m-%dT%H:%M:%SZ')}</time>"
        lineas.append(f'<trkpt lat="{f.lat:.6f}" lon="{f.lon:.6f}">{extra}</trkpt>')
    lineas.append("</trkseg></trk></gpx>")
    with open(ruta, "w", encoding="utf-8") as fh:
        fh.write("\n".join(lineas) + "\n")
