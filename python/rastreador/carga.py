"""Carga útil de 11 bytes del rastreador 78a (la misma que carga.h).

Formato, big endian (el orden de red):
  bytes 0–2   latitud  int24 = round(lat · 2²³/90)    paso ≈ 1,19 m
  bytes 3–5   longitud int24 = round(lon · 2²³/180)   paso ≈ 2,39 m·cos(lat)
  bytes 6–7   altitud  int16, m
  byte  8     velocidad uint8, km/h (satura en 255)
  byte  9     batería  uint8 = (mV − 2000)/10, de 2,00 a 4,55 V
  byte  10    banderas: bit0 fijo válido, bit1 fuera de la geovalla,
              bit2 en movimiento, bit3 alarma (cambió la geovalla),
              bits 4–7 satélites usados (satura en 15)
Lo decodifica también web/lora/decodificador_ttn_78.js en la consola de TTN.
"""
from __future__ import annotations

import math

LARGO = 11
ESCALA_LAT = (1 << 23) / 90
ESCALA_LON = (1 << 23) / 180
FIJO, FUERA, MOVIMIENTO, ALARMA = 1, 2, 4, 8


def _redondeo(x: float) -> int:
    """Redondeo con los medios hacia fuera del cero, como el C++ (no el del banquero)."""
    return int(math.copysign(math.floor(abs(x) + 0.5), x))


def _int24(x: float) -> int:
    return max(-(1 << 23) + 1, min((1 << 23) - 1, _redondeo(x)))


def codificar(lat: float, lon: float, alt_m: float, vel_kmh: float, bat_mv: int,
              fijo: bool, fuera: bool, movimiento: bool, alarma: bool, sats: int) -> bytes:
    la, lo = _int24(lat * ESCALA_LAT), _int24(lon * ESCALA_LON)
    alt = max(-32768, min(32767, _redondeo(alt_m)))
    vel = max(0, min(255, _redondeo(vel_kmh)))
    bat = max(0, min(255, int((int(bat_mv) - 2000) / 10)))
    ban = (FIJO * fijo) | (FUERA * fuera) | (MOVIMIENTO * movimiento) | (ALARMA * alarma)
    ban |= min(15, max(0, sats)) << 4
    return (la.to_bytes(3, "big", signed=True) + lo.to_bytes(3, "big", signed=True)
            + alt.to_bytes(2, "big", signed=True) + bytes([vel, bat, ban]))


def decodificar(datos) -> dict:
    b = bytes(datos)
    if len(b) != LARGO:
        raise ValueError(f"esperaba {LARGO} bytes y llegan {len(b)}")
    ban = b[10]
    return {"lat": int.from_bytes(b[0:3], "big", signed=True) / ESCALA_LAT,
            "lon": int.from_bytes(b[3:6], "big", signed=True) / ESCALA_LON,
            "alt_m": int.from_bytes(b[6:8], "big", signed=True),
            "vel_kmh": b[8], "bateria_v": (2000 + 10 * b[9]) / 1000,
            "fijo": bool(ban & FIJO), "fuera": bool(ban & FUERA),
            "movimiento": bool(ban & MOVIMIENTO), "alarma": bool(ban & ALARMA),
            "sats": ban >> 4}
