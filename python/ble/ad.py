"""Estructuras AD de los anuncios BLE (capítulo 45).

Un anuncio (o una respuesta al escaneo) lleva hasta 31 bytes de datos
en el modo heredado. Son una lista de estructuras AD (Advertising
Data), cada una con tres campos:

    longitud (1 B) | tipo (1 B) | valor (longitud - 1 B)

La longitud cuenta el tipo y el valor, no a sí misma. Una longitud 0
termina la lista antes de tiempo (relleno con ceros).

Fuentes:
- Core Specification 6.0, Vol 3, Part C, §11 (formato) y Core
  Specification Supplement v12 (CSS), Part A (tipos y su contenido).
- Assigned Numbers del Bluetooth SIG, core/ad_types.yaml (códigos).
- Core 6.0, Vol 3, Part B, §2.5.1: UUID base
  00000000-0000-1000-8000-00805F9B34FB.
"""
from __future__ import annotations

import re
from dataclasses import dataclass

BASE_UUID = "-0000-1000-8000-00805f9b34fb"

# Tipos AD (Assigned Numbers, core/ad_types.yaml).
TIPOS = {
    0x01: "Flags",
    0x02: "UUID 16 bits (lista incompleta)",
    0x03: "UUID 16 bits (lista completa)",
    0x04: "UUID 32 bits (lista incompleta)",
    0x05: "UUID 32 bits (lista completa)",
    0x06: "UUID 128 bits (lista incompleta)",
    0x07: "UUID 128 bits (lista completa)",
    0x08: "Nombre abreviado",
    0x09: "Nombre completo",
    0x0A: "Potencia de emisión",
    0x16: "Datos de servicio (UUID 16 bits)",
    0x19: "Apariencia",
    0x24: "URI",
    0xFF: "Datos de fabricante",
}

# Bits del tipo Flags (CSS v12, Part A, §1.3.2, tabla 1.4).
BITS_FLAGS = {
    0: "LE Limited Discoverable",
    1: "LE General Discoverable",
    2: "BR/EDR Not Supported",
    3: "LE y BR/EDR a la vez (controlador)",
}


class ErrorAD(ValueError):
    """Los bytes no forman una lista válida de estructuras AD."""


@dataclass(frozen=True)
class EstructuraAD:
    tipo: int
    valor: bytes

    @property
    def nombre(self) -> str:
        return TIPOS.get(self.tipo, f"tipo 0x{self.tipo:02X}")


def estructuras(datos: bytes) -> list[EstructuraAD]:
    """Parte los datos de un anuncio en sus estructuras AD."""
    lista, i = [], 0
    while i < len(datos):
        n = datos[i]
        if n == 0:          # terminación anticipada: relleno
            break
        if i + 1 + n > len(datos):
            raise ErrorAD(f"la estructura en el byte {i} dice {n} B "
                          f"y solo quedan {len(datos) - i - 1}")
        valor = bytes(datos[i + 2:i + 1 + n])
        lista.append(EstructuraAD(datos[i + 1], valor))
        i += 1 + n
    return lista


def construir(lista: list[tuple[int, bytes]]) -> bytes:
    """Lo contrario de estructuras(): [(tipo, valor), ...] -> bytes."""
    salida = bytearray()
    for tipo, valor in lista:
        if len(valor) > 254:
            raise ErrorAD("una estructura AD no pasa de 255 B")
        salida += bytes([len(valor) + 1, tipo]) + valor
    return bytes(salida)


def uuid16_a_128(u: int) -> str:
    """0x180F -> '0000180f-0000-1000-8000-00805f9b34fb'."""
    return f"0000{u:04x}{BASE_UUID}"


def uuid128_desde_le(b: bytes) -> str:
    """16 bytes tal como viajan (little-endian) -> texto 8-4-4-4-12."""
    if len(b) != 16:
        raise ErrorAD("un UUID de 128 bits ocupa 16 B")
    h = b[::-1].hex()
    return f"{h[:8]}-{h[8:12]}-{h[12:16]}-{h[16:20]}-{h[20:]}"


def flags_texto(v: int) -> list[str]:
    return [txt for bit, txt in BITS_FLAGS.items() if v >> bit & 1]


def decodificar(datos: bytes) -> dict:
    """Devuelve un diccionario con lo que entiende de cada estructura.

    Claves posibles: flags, nombre, nombre_abreviado, uuids16, uuids128,
    tx_dbm, apariencia, servicio (dict UUID16 -> bytes), fabricante
    (dict Company ID -> bytes), uri y otros (lista de tipos ignorados).
    """
    r: dict = {"uuids16": [], "uuids128": [], "servicio": {},
               "fabricante": {}, "otros": []}
    for e in estructuras(datos):
        t, v = e.tipo, e.valor
        if t == 0x01 and len(v) >= 1:
            r["flags"] = v[0]
        elif t in (0x02, 0x03):
            if len(v) % 2:
                raise ErrorAD("lista de UUID de 16 bits impar")
            r["uuids16"] += [int.from_bytes(v[k:k + 2], "little")
                             for k in range(0, len(v), 2)]
        elif t in (0x06, 0x07):
            if len(v) % 16:
                raise ErrorAD("lista de UUID de 128 bits mal formada")
            r["uuids128"] += [uuid128_desde_le(v[k:k + 16])
                              for k in range(0, len(v), 16)]
        elif t == 0x08:
            r["nombre_abreviado"] = v.decode("utf-8", "replace")
        elif t == 0x09:
            r["nombre"] = v.decode("utf-8", "replace")
        elif t == 0x0A and len(v) == 1:
            r["tx_dbm"] = int.from_bytes(v, "little", signed=True)
        elif t == 0x16 and len(v) >= 2:
            r["servicio"][int.from_bytes(v[:2], "little")] = v[2:]
        elif t == 0x19 and len(v) == 2:
            r["apariencia"] = int.from_bytes(v, "little")
        elif t == 0x24 and len(v) >= 1:
            r["uri"] = (v[0], v[1:].decode("utf-8", "replace"))
        elif t == 0xFF and len(v) >= 2:
            r["fabricante"][int.from_bytes(v[:2], "little")] = v[2:]
        else:
            r["otros"].append(t)
    return r


# Línea que imprime el escáner 45a:
#   ANUNCIO aa:bb:cc:dd:ee:ff conectable rssi=-61 datos=0201...
RE_LINEA = re.compile(
    r"^ANUNCIO (?P<dir>[0-9a-f:]{17}) (?P<tipo>\S+) "
    r"rssi=(?P<rssi>-?\d+) "
    r"datos=(?P<hex>[0-9a-f]*)")


def leer_linea_escaner(linea: str) -> dict | None:
    """Línea de 45a -> {direccion, conectable, rssi, ad}."""
    m = RE_LINEA.match(linea.strip())
    if not m:
        return None
    return {"direccion": m["dir"],
            "conectable": m["tipo"] == "conectable",
            "rssi": int(m["rssi"]),
            "ad": decodificar(bytes.fromhex(m["hex"]))}
