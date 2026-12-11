"""Tramas UBX de u-blox: B5 62, clase, ID, longitud (LE), carga, CK_A CK_B.

La suma de control es Fletcher de 8 bits sobre clase, ID, longitud y
carga (u-blox, «Receiver Description and Protocol Specification»).
"""
from __future__ import annotations

import struct


def fletcher8(datos: bytes) -> bytes:
    a = b = 0
    for x in datos:
        a = (a + x) & 0xFF
        b = (b + a) & 0xFF
    return bytes([a, b])


def trama_ubx(clase: int, ident: int, carga: bytes = b"") -> bytes:
    cuerpo = bytes([clase, ident]) + struct.pack("<H", len(carga)) + carga
    return b"\xb5\x62" + cuerpo + fletcher8(cuerpo)


def cfg_rate(hz: float) -> bytes:
    """UBX-CFG-RATE: measRate (ms), navRate = 1, timeRef = 1 (GPS)."""
    return trama_ubx(0x06, 0x08, struct.pack("<HHH", round(1000 / hz), 1, 1))


def comprobar(trama: bytes) -> bool:
    if len(trama) < 8 or trama[:2] != b"\xb5\x62":
        return False
    n = struct.unpack_from("<H", trama, 4)[0]
    if len(trama) != 8 + n:
        return False
    return fletcher8(trama[2:-2]) == trama[-2:]
