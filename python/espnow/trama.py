"""Trama de ESP-NOW y carga del sensor del capítulo 44.

Estructura según la guía de ESP-IDF v5.5 («ESP-NOW», Frame Format):
trama de acción 802.11 específica del fabricante.

  cabecera MAC (24 B): control 0xD0 0x00 (gestión, acción;
      FromDS = ToDS = 0), duración, dirección 1 = destino,
      dirección 2 = origen, dirección 3 = FF:FF:FF:FF:FF:FF, secuencia
  categoría (1 B) = 127, «vendor specific»
  OUI (3 B) = 18:FE:34, de Espressif
  valores aleatorios (4 B), contra ataques de repetición
  elemento del fabricante: ID 221 (1 B), longitud (1 B) = 3 + 1 + 1
      + cuerpo (≤ 255), OUI (3 B), tipo 4 = ESP-NOW (1 B),
      versión (1 B), cuerpo (0–250 B)
  FCS (4 B): CRC-32 de la trama

Las cabeceras suman 24 + 1 + 3 + 4 + 7 + 4 = 43 bytes por trama.
"""
from __future__ import annotations

import os
import struct
import zlib
from dataclasses import dataclass

OUI = bytes([0x18, 0xFE, 0x34])
DIFUSION = bytes([0xFF] * 6)
SOBRECARGA = 24 + 1 + 3 + 4 + 7 + 4        # bytes que no son datos
MAX_CUERPO_V1 = 250


class ErrorTrama(ValueError):
    pass


def construir_trama(destino: bytes, origen: bytes, cuerpo: bytes,
                    version: int = 1, secuencia: int = 0,
                    aleatorio: bytes | None = None) -> bytes:
    if len(cuerpo) > MAX_CUERPO_V1:
        raise ErrorTrama("cuerpo de más de 250 bytes en un elemento")
    cab = (bytes([0xD0, 0x00]) + b"\x00\x00" + destino + origen
           + DIFUSION + struct.pack("<H", (secuencia & 0xFFF) << 4))
    elemento = (bytes([221, 3 + 1 + 1 + len(cuerpo)]) + OUI
                + bytes([4, version]) + cuerpo)
    alea = aleatorio if aleatorio is not None else os.urandom(4)
    trama = cab + bytes([127]) + OUI + alea + elemento
    return trama + struct.pack("<I", zlib.crc32(trama))


def leer_trama(t: bytes) -> dict:
    """Comprueba la trama; devuelve destino, origen, versión, cuerpo."""
    if len(t) < SOBRECARGA:
        raise ErrorTrama("trama demasiado corta")
    if struct.unpack("<I", t[-4:])[0] != zlib.crc32(t[:-4]):
        raise ErrorTrama("FCS incorrecta")
    if t[0] != 0xD0 or t[1] & 0x03:
        raise ErrorTrama("no es una trama de acción sin DS")
    if t[24] != 127 or t[25:28] != OUI:
        raise ErrorTrama("categoría u OUI que no son de ESP-NOW")
    e = t[32:-4]
    if e[0] != 221 or e[2:5] != OUI or e[5] != 4:
        raise ErrorTrama("elemento que no es de ESP-NOW")
    largo = e[1] - 5
    if largo != len(e) - 7:
        raise ErrorTrama("longitud del elemento incoherente")
    return {"destino": t[4:10], "origen": t[10:16],
            "difusion": t[4:10] == DIFUSION, "version": e[6],
            "cuerpo": e[7:7 + largo]}


def tiempo_en_aire_us(cuerpo: int, mbps: float = 1.0,
                      preambulo_us: float = 192.0) -> float:
    """Duración de la trama: preámbulo y cabecera PLCP largos de
    802.11b (192 µs) más los bytes de la MPDU a la tasa dada."""
    return preambulo_us + (SOBRECARGA + cuerpo) * 8 / mbps


@dataclass
class MedidaSensor:
    """Carga del sensor 44d (12 bytes, little endian, sin relleno)."""
    secuencia: int
    temp_c: float
    bateria_mv: int
    activo_ms: int
    FORMATO = struct.Struct("<BBIhHH")
    TIPO, VERSION = 0x4C, 1

    def a_bytes(self) -> bytes:
        return self.FORMATO.pack(self.TIPO, self.VERSION,
                                 self.secuencia,
                                 round(self.temp_c * 100),
                                 self.bateria_mv, self.activo_ms)

    @classmethod
    def de_bytes(cls, b: bytes) -> "MedidaSensor":
        if len(b) != cls.FORMATO.size:
            raise ErrorTrama(f"carga de {len(b)} bytes, se esperan "
                             f"{cls.FORMATO.size}")
        tipo, ver, seq, t, mv, act = cls.FORMATO.unpack(b)
        if (tipo, ver) != (cls.TIPO, cls.VERSION):
            raise ErrorTrama("tipo o versión de carga desconocidos")
        return cls(seq, t / 100, mv, act)
