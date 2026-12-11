"""Carga útil binaria del nodo LoRaWAN 51d: 5 bytes y no un JSON de 30.

Formato (big endian, el orden de red):
  bytes 0–1  temperatura en centésimas de grado (int16 con signo)
  bytes 2–3  tensión de la batería en milivoltios (uint16)
  byte  4    contador de envíos módulo 256 (uint8)
Lo codifica src/main.cpp del 51d y lo decodifica, en la consola de
TTN, web/lora/decodificador_ttn.js.
"""
from __future__ import annotations

import struct

FORMATO = ">hHB"
LARGO = struct.calcsize(FORMATO)   # 5 bytes


def codificar(temperatura_c: float, bateria_mv: int, n: int) -> bytes:
    t = round(temperatura_c * 100)
    if not -32768 <= t <= 32767:
        raise ValueError("temperatura fuera de rango (±327,67 °C)")
    return struct.pack(FORMATO, t, bateria_mv & 0xFFFF, n & 0xFF)


def decodificar(datos) -> dict:
    """Equivalente en Python del decodeUplink() de TTN."""
    b = bytes(datos)
    if len(b) != LARGO:
        raise ValueError(f"esperaba {LARGO} bytes y llegan {len(b)}")
    t, mv, n = struct.unpack(FORMATO, b)
    return {"temperatura_c": t / 100, "bateria_v": mv / 1000,
            "contador": n}
