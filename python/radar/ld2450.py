"""Decodificador de las tramas UART del HLK-LD2450 (capítulo 22).

Trama (protocolo serie V1.02 de Hi-Link): AA FF 03 00 | 3 blancos de
8 bytes | 55 CC. Cada blanco: x (mm), y (mm), velocidad (cm/s) y
resolución de distancia (mm), en little endian.

Ojo con el signo: no es complemento a dos. El bit 15 es el signo y
vale 1 para los positivos; los otros 15 bits son el valor absoluto.
"""
from __future__ import annotations

import math
import struct

CABECERA, FIN = bytes.fromhex("AAFF0300"), bytes.fromhex("55CC")
LARGO = 30


def con_signo(v):
    """Signo y magnitud del LD2450: bit 15 = 1 → positivo."""
    return (v & 0x7FFF) if v & 0x8000 else -(v & 0x7FFF)


def decodificar(trama):
    if (trama[:4] != CABECERA or trama[-2:] != FIN
            or len(trama) != LARGO):
        raise ValueError("trama del LD2450 mal formada")
    blancos = []
    for k in range(3):
        x, y, v, res = struct.unpack_from("<HHHH", trama, 4 + 8 * k)
        if x == y == v == res == 0:
            continue                       # hueco vacío
        xm, ym = con_signo(x), con_signo(y)
        blancos.append({"x_mm": xm, "y_mm": ym, "v_cms": con_signo(v),
                        "res_mm": res,
                        "dist_mm": round(math.hypot(xm, ym)),
                        "angulo": round(math.degrees(
                            math.atan2(xm, ym)), 1)})
    return blancos


class Lector:
    def __init__(self):
        self.buf = bytearray()

    def meter(self, datos):
        self.buf += datos
        salida = []
        while True:
            i = self.buf.find(CABECERA)
            if i < 0:
                del self.buf[:-3]
                return salida
            del self.buf[:i]
            if len(self.buf) < LARGO:
                return salida
            if bytes(self.buf[LARGO - 2:LARGO]) != FIN:
                del self.buf[:1]
                continue
            salida.append(decodificar(bytes(self.buf[:LARGO])))
            del self.buf[:LARGO]
