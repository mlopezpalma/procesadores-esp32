"""Tramas con CRC-16 de los proyectos 10b y 57a, en Python.

  0x7E | largo | secuencia | datos (0-32 B) | CRC alto | CRC bajo

CRC-16/CCITT-FALSE (polinomio 0x1021, inicio 0xFFFF) sobre largo,
secuencia y datos; el de «123456789» vale 0x29B1. Los datos de 57a
empiezan por un byte de tipo (MEDIDA, ORDEN, RESPUESTA).
"""
from __future__ import annotations

import struct

from .mensajes import CODIGOS, Medida, Orden, Respuesta

INICIO = 0x7E
MAX_DATOS = 32
T_MEDIDA, T_ORDEN, T_RESP = 0x01, 0x02, 0x03
ERRORES = {0: "ok", 1: "código o valor no válidos", 2: "mal formada"}


def crc16(datos: bytes, crc: int = 0xFFFF) -> int:
    """Bit a bit, igual que crc16() de main.cpp."""
    for b in datos:
        crc ^= b << 8
        for _ in range(8):
            crc = ((crc << 1) ^ 0x1021 if crc & 0x8000
                   else crc << 1) & 0xFFFF
    return crc


def trama(sec: int, datos: bytes) -> bytes:
    if len(datos) > MAX_DATOS:
        raise ValueError(f"{len(datos)} B de datos: máximo {MAX_DATOS}")
    cuerpo = bytes([len(datos), sec & 0xFF]) + datos
    return bytes([INICIO]) + cuerpo + crc16(cuerpo).to_bytes(2, "big")


class Desentramador:
    """Recibe bytes a trozos y devuelve tramas buenas (sec, datos).

    A diferencia del receptor de 10b, si una trama sale mala vuelve
    a buscar el inicio en el byte siguiente al 0x7E falso: un 0x7E
    dentro de los datos o el texto del arranque no hacen perder la
    trama buena que viene detrás.
    """

    def __init__(self) -> None:
        self.buf = bytearray()
        self.descartadas = 0

    def anadir(self, trozo: bytes) -> list[tuple[int, bytes]]:
        self.buf += trozo
        buenas = []
        while True:
            i = self.buf.find(INICIO)
            if i < 0:
                self.buf.clear()
                return buenas
            del self.buf[:i]               # basura antes del inicio
            if len(self.buf) < 2:
                return buenas
            largo = self.buf[1]
            if largo > MAX_DATOS:
                del self.buf[0]            # 0x7E falso
                self.descartadas += 1
                continue
            if len(self.buf) < largo + 5:
                return buenas              # falta el resto
            cuerpo = bytes(self.buf[1:largo + 3])
            crc = int.from_bytes(self.buf[largo + 3:largo + 5], "big")
            if crc16(cuerpo) == crc:
                buenas.append((cuerpo[1], cuerpo[2:]))
                del self.buf[:largo + 5]
            else:
                del self.buf[0]
                self.descartadas += 1


# ---- cargas de 57a (little-endian, como el ESP32)
def medida(datos: bytes, origen: str = "serie") -> Medida:
    if len(datos) != 8 or datos[0] != T_MEDIDA:
        raise ValueError("no es una MEDIDA de 8 B")
    t_ms, temp, led = struct.unpack("<IhB", datos[1:])
    return Medida(t_ms, temp / 100, bool(led), origen=origen)


def datos_medida(m: Medida) -> bytes:
    return bytes([T_MEDIDA]) + struct.pack(
        "<IhB", m.t_ms, round(m.temp * 100), int(m.led))


def datos_orden(o: Orden) -> bytes:
    return struct.pack("<BBi", T_ORDEN, CODIGOS[o.codigo], o.valor)


def orden(datos: bytes) -> tuple[int, int]:
    """(código, valor) de una ORDEN; para el ESP32 simulado."""
    if len(datos) != 6 or datos[0] != T_ORDEN:
        raise ValueError("no es una ORDEN de 6 B")
    _, cod, valor = struct.unpack("<BBi", datos)
    return cod, valor


def datos_respuesta(cod: int, error: int, valor: int) -> bytes:
    return struct.pack("<BBBi", T_RESP, cod, error, valor)


def respuesta(datos: bytes) -> Respuesta:
    if len(datos) != 7 or datos[0] != T_RESP:
        raise ValueError("no es una RESPUESTA de 7 B")
    _, cod, err, valor = struct.unpack("<BBBi", datos)
    nombre = {v: k for k, v in CODIGOS.items()}.get(cod, str(cod))
    if err:
        return Respuesta(False, f"error {nombre} {valor}: "
                                f"{ERRORES.get(err, err)}")
    return Respuesta(True, f"ok {nombre} {valor}")
