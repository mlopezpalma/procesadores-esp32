"""Lee un GPS por el puerto serie y guarda la ruta en GPX y CSV.

Sirve un módulo conectado con un adaptador USB-serie (3,3 V) o un
ESP32 con el proyecto 23a en modo crudo (orden «c»).
"""
from __future__ import annotations

import csv

import serial

from .gpx import escribir_gpx
from .nmea import Acumulador


def lineas_serie(puerto: str, baudios: int = 9600):
    with serial.Serial(puerto, baudios, timeout=2) as s:
        while True:
            crudo = s.readline()
            if crudo:
                yield crudo.decode("ascii", errors="replace").strip()


def registrar(lineas, gpx=None, csv_ruta=None, maximo=None, eco=print):
    """Convierte líneas NMEA en fijos; devuelve la lista de fijos."""
    acu, fijos, malas = Acumulador(), [], 0
    for ln in lineas:
        if not ln.startswith(("$", "!")):
            continue
        f = acu.anadir(ln)
        if f is None:
            from .nmea import frase_valida
            malas += not frase_valida(ln)
            continue
        fijos.append(f)
        if eco:
            eco(f"{f.hora:%H:%M:%S} {f.lat:.6f} {f.lon:.6f} "
                f"{f.velocidad_kmh:.1f} km/h sat={f.satelites} hdop={f.hdop}")
        if maximo and len(fijos) >= maximo:
            break
    if gpx:
        escribir_gpx(gpx, fijos)
    if csv_ruta:
        with open(csv_ruta, "w", newline="", encoding="utf-8") as fh:
            w = csv.writer(fh)
            w.writerow(["hora", "lat", "lon", "alt", "kmh", "sat", "hdop"])
            for f in fijos:
                w.writerow([f.hora.isoformat(), f.lat, f.lon, f.alt,
                            round(f.velocidad_kmh, 2), f.satelites, f.hdop])
    registrar.malas = malas
    return fijos
