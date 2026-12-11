"""Protocolo del mando BLE del robot 75a (capítulo 75), en Python.

Los mismos UUID y bytes que src/mando_ble.cpp del proyecto 75a y que
web/robot/protocolo.js. Sirve para mandar el robot desde el PC con
bleak y para que las pruebas comprueben que las tres versiones casan.
"""
from __future__ import annotations

import struct

RAIZ = "-5c1e-4b8a-9d3f-2e6b0c4a8f15"
SERVICIO = "7a740001" + RAIZ
ORDEN = "7a740002" + RAIZ
ESTADO = "7a740003" + RAIZ
TIPOS = {"mando": 0, "parar": 1, "manual": 2, "auto": 3, "rearmar": 4}


def _int8(x: float) -> int:
    return max(-127, min(127, round(x)))


def codificar_orden(tipo: str, v: float = 0.0, w: float = 0.0) -> bytes:
    """v en m/s (paso de 1 cm/s) y w en rad/s (paso de 0,05 rad/s)."""
    return struct.pack("<Bbb", TIPOS[tipo], _int8(v * 100), _int8(w / 0.05))


def decodificar_orden(b: bytes) -> tuple[int, float, float]:
    tipo, v, w = struct.unpack("<Bbb", b)
    return tipo, v * 0.01, w * 0.05


def codificar_estado(estado: int, motivo: int, v: float, d_obst: float | None,
                     bateria: float) -> bytes:
    d = 65535 if d_obst is None else round(d_obst * 1000)
    return struct.pack("<BBhHH", estado, motivo, round(v * 1000), d, round(bateria * 1000))


def decodificar_estado(b: bytes) -> dict:
    estado, motivo, v, d, mv = struct.unpack("<BBhHH", b)
    return {"estado": estado, "motivo": motivo, "v": v / 1000,
            "d_obst": None if d == 65535 else d / 1000, "bateria": mv / 1000}
