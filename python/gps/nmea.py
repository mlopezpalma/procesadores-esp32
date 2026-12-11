"""Frases NMEA 0183: suma de control y lectura con pynmea2.

Una frase es  $TTFFF,campo,campo,...*HH<CR><LF>
  TT   emisor («talker»): GP = GPS, GL = GLONASS, GA = Galileo,
       GB/BD = BeiDou, GN = varias constelaciones
  FFF  tipo de frase: GGA, RMC, GSV, VTG...
  HH   suma de control: XOR de todos los caracteres entre «$» y
       «*», sin incluirlos, escrita en dos cifras hexadecimales.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone

import pynmea2


def checksum(frase: str) -> int:
    """XOR de los caracteres entre '$' (o '!') y '*'."""
    frase = frase.strip()
    ini = 1 if frase[:1] in "$!" else 0
    fin = frase.find("*")
    cuerpo = frase[ini:fin if fin >= 0 else len(frase)]
    x = 0
    for c in cuerpo:
        x ^= ord(c)
    return x


def frase_valida(frase: str) -> bool:
    """Cierto si la frase lleva '*HH' y HH coincide con la suma."""
    frase = frase.strip()
    if not frase.startswith(("$", "!")) or len(frase) < 4:
        return False
    if frase[-3] != "*":
        return False
    try:
        return int(frase[-2:], 16) == checksum(frase)
    except ValueError:
        return False


def poner_checksum(cuerpo: str) -> str:
    """'GPGGA,...' o '$GPGGA,...' -> '$GPGGA,...*HH'."""
    cuerpo = cuerpo.lstrip("$").split("*")[0]
    return f"${cuerpo}*{checksum('$' + cuerpo):02X}"


@dataclass
class Fijo:
    """Una posición con lo que el capítulo necesita."""
    lat: float
    lon: float
    alt: float | None = None
    hora: datetime | None = None
    velocidad_kmh: float | None = None
    rumbo: float | None = None
    satelites: int | None = None
    hdop: float | None = None


def leer_frase(frase: str):
    """Devuelve el objeto de pynmea2, o None si la suma no cuadra."""
    if not frase_valida(frase):
        return None
    try:
        return pynmea2.parse(frase.strip(), check=True)
    except pynmea2.ParseError:
        return None


class Acumulador:
    """Junta GGA (altitud, satélites, HDOP) y RMC (fecha, velocidad,
    rumbo) del mismo instante en un único Fijo."""

    def __init__(self):
        self.gga = None
        self.rmc = None

    def anadir(self, frase: str) -> Fijo | None:
        m = leer_frase(frase)
        if m is None:
            return None
        tipo = m.sentence_type
        if tipo == "GGA":
            self.gga = m
        elif tipo == "RMC":
            self.rmc = m
        else:
            return None
        if self.rmc is None or self.rmc.status != "A":
            return None
        if self.gga is None or self.gga.timestamp != self.rmc.timestamp:
            return None
        g, r = self.gga, self.rmc
        hora = datetime.combine(r.datestamp, r.timestamp)
        if hora.tzinfo is None:
            hora = hora.replace(tzinfo=timezone.utc)
        self.gga = self.rmc = None
        return Fijo(lat=r.latitude, lon=r.longitude,
                    alt=float(g.altitude) if g.altitude is not None else None,
                    hora=hora,
                    velocidad_kmh=float(r.spd_over_grnd or 0) * 1.852,
                    rumbo=float(r.true_course) if r.true_course else None,
                    satelites=int(g.num_sats or 0),
                    hdop=float(g.horizontal_dil) if g.horizontal_dil else None)
