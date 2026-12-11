"""Uso:
  python -m gps leer /dev/ttyUSB0 [--baudios 9600] [--n 600] [--gpx ruta.gpx]
  python -m gps archivo captura.nmea [--gpx ruta.gpx]
  python -m gps mapa ruta.gpx [--html ruta.html]
  python -m gps distancia LAT1 LON1 LAT2 LON2
"""
from __future__ import annotations

import argparse
import sys

from .geo import distancia_haversine, rumbo_inicial
from .gpx import leer_gpx
from .lector import lineas_serie, registrar


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="python -m gps")
    sub = ap.add_subparsers(dest="orden", required=True)
    a = sub.add_parser("leer")
    a.add_argument("puerto")
    a.add_argument("--baudios", type=int, default=9600)
    a.add_argument("--n", type=int, default=None)
    a.add_argument("--gpx", default="ruta.gpx")
    a.add_argument("--csv", default=None)
    b = sub.add_parser("archivo")
    b.add_argument("nmea")
    b.add_argument("--gpx", default=None)
    c = sub.add_parser("mapa")
    c.add_argument("gpx")
    c.add_argument("--html", default="ruta.html")
    d = sub.add_parser("distancia")
    for k in ("lat1", "lon1", "lat2", "lon2"):
        d.add_argument(k, type=float)
    x = ap.parse_args(argv)
    if x.orden == "leer":
        try:
            registrar(lineas_serie(x.puerto, x.baudios), x.gpx, x.csv, x.n)
        except KeyboardInterrupt:
            pass
    elif x.orden == "archivo":
        with open(x.nmea, encoding="ascii", errors="replace") as fh:
            fijos = registrar((l.strip() for l in fh), x.gpx)
        print(f"{len(fijos)} fijos; {registrar.malas} frases con suma errónea")
    elif x.orden == "mapa":
        from .mapa import dibujar
        pts = [(p["lat"], p["lon"]) for p in leer_gpx(x.gpx)]
        lon = dibujar(pts, x.html)
        print(f"{len(pts)} puntos, {lon:.1f} m; mapa en {x.html}")
    else:
        print(f"{distancia_haversine(x.lat1, x.lon1, x.lat2, x.lon2):.1f} m, "
              f"rumbo {rumbo_inicial(x.lat1, x.lon1, x.lat2, x.lon2):.1f}°")
    return 0


if __name__ == "__main__":
    sys.exit(main())
