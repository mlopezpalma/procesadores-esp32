"""Balizas BLE: iBeacon y Eddystone (capítulo 46).

iBeacon va en los datos de fabricante de Apple (Company ID 0x004C,
que viaja en little-endian: 4C 00). Después, tipo 0x02, longitud 0x15
(21 B), UUID de proximidad (16 B), major y minor (2 B cada uno, en
big-endian) y la potencia medida a 1 m (int8, dBm). Fuentes: Apple,
«Getting Started with iBeacon» (campos y calibración a 1 m); mapa de
bytes y prefijo 02 01 06 1A FF 4C 00 02 15 según
en.wikipedia.org/wiki/IBeacon (la especificación de Apple no es
pública).

Eddystone (github.com/google/eddystone) va en los datos del servicio
0xFEAA. El primer byte es el tipo de trama: UID 0x00, URL 0x10,
TLM 0x20, EID 0x30. Todos los campos de varios bytes, en big-endian.
"""
from __future__ import annotations

from dataclasses import dataclass

APPLE = 0x004C
EDDYSTONE = 0xFEAA

# Eddystone-URL: prefijos de esquema y expansiones de texto.
ESQUEMAS = {0x00: "http://www.", 0x01: "https://www.",
            0x02: "http://", 0x03: "https://"}
EXPANSIONES = {0x00: ".com/", 0x01: ".org/", 0x02: ".edu/",
               0x03: ".net/", 0x04: ".info/", 0x05: ".biz/",
               0x06: ".gov/", 0x07: ".com", 0x08: ".org",
               0x09: ".edu", 0x0A: ".net", 0x0B: ".info",
               0x0C: ".biz", 0x0D: ".gov"}


class ErrorBaliza(ValueError):
    pass


@dataclass(frozen=True)
class IBeacon:
    uuid: str
    major: int
    minor: int
    potencia_1m: int   # dBm medidos a 1 m


def ibeacon(fabricante: bytes) -> IBeacon:
    """Datos de fabricante de Apple SIN el Company ID (ya quitado)."""
    if len(fabricante) != 23 or fabricante[:2] != b"\x02\x15":
        raise ErrorBaliza("no es un iBeacon (02 15 + 21 B)")
    u = fabricante[2:18].hex()
    texto = f"{u[:8]}-{u[8:12]}-{u[12:16]}-{u[16:20]}-{u[20:]}"
    return IBeacon(texto,
                   int.from_bytes(fabricante[18:20], "big"),
                   int.from_bytes(fabricante[20:22], "big"),
                   int.from_bytes(fabricante[22:23], "big",
                                  signed=True))


def construir_ibeacon(uuid: bytes, major: int, minor: int,
                      potencia_1m: int) -> bytes:
    """Datos de fabricante completos, con el Company ID delante."""
    return (APPLE.to_bytes(2, "little") + b"\x02\x15" + uuid
            + major.to_bytes(2, "big") + minor.to_bytes(2, "big")
            + potencia_1m.to_bytes(1, "big", signed=True))


def eddystone(trama: bytes) -> dict:
    """Decodifica los datos del servicio 0xFEAA (sin el UUID)."""
    if not trama:
        raise ErrorBaliza("trama Eddystone vacía")
    tipo = trama[0]
    if tipo == 0x00:                         # UID
        if len(trama) not in (18, 20):
            raise ErrorBaliza("UID: 18 o 20 B")
        return {"tipo": "UID",
                "potencia_0m": int.from_bytes(trama[1:2], "big",
                                              signed=True),
                "espacio": trama[2:12].hex(),
                "instancia": trama[12:18].hex()}
    if tipo == 0x10:                         # URL
        if len(trama) < 4 or trama[2] not in ESQUEMAS:
            raise ErrorBaliza("URL: esquema desconocido")
        url = ESQUEMAS[trama[2]] + "".join(
            EXPANSIONES.get(b, chr(b)) if b < 0x21 or b > 0x7E
            else chr(b) for b in trama[3:])
        return {"tipo": "URL",
                "potencia_0m": int.from_bytes(trama[1:2], "big",
                                              signed=True),
                "url": url}
    if tipo == 0x20:                         # TLM sin cifrar
        if len(trama) != 14 or trama[1] != 0x00:
            raise ErrorBaliza("TLM: 14 B y versión 0")
        t88 = int.from_bytes(trama[4:6], "big", signed=True)
        return {"tipo": "TLM",
                "mv": int.from_bytes(trama[2:4], "big"),
                "temperatura": None if t88 == -0x8000 else t88 / 256,
                "anuncios": int.from_bytes(trama[6:10], "big"),
                "segundos": int.from_bytes(trama[10:14], "big") / 10}
    if tipo == 0x30:
        return {"tipo": "EID", "eid": trama[2:10].hex()}
    raise ErrorBaliza(f"tipo de trama 0x{tipo:02X} desconocido")


def codificar_url(url: str) -> bytes:
    """URL -> esquema + texto con expansiones (para Eddystone-URL)."""
    for cod, pre in sorted(ESQUEMAS.items(), key=lambda x: -len(x[1])):
        if url.startswith(pre):
            resto, salida = url[len(pre):], bytearray([cod])
            break
    else:
        raise ErrorBaliza("la URL debe empezar por http:// o https://")
    exp = sorted(EXPANSIONES.items(), key=lambda x: -len(x[1]))
    while resto:
        for cod, txt in exp:
            if resto.startswith(txt):
                salida.append(cod)
                resto = resto[len(txt):]
                break
        else:
            salida += resto[0].encode("ascii")
            resto = resto[1:]
    if len(salida) - 1 > 17:
        raise ErrorBaliza("URL codificada de más de 17 B")
    return bytes(salida)
