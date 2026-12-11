"""Mapas de registros de los capítulos de Modbus.

Un mapa es una lista de Registro: nombre, tabla (bobina, entrada,
retencion, lectura), dirección en la trama (desde 0), número de
registros de 16 bits, tipo y escala. Lo usan el esclavo simulado, el
cliente y las pruebas, y repite los mismos números que el C++ de los
proyectos 54a, 54b y 55d.

Fuentes de los mapas de terceros:
  SDM120:  Eastron, «SDM120 Modbus Protocol», tabla de registros de
           entrada (función 04), flotantes IEEE 754 de 32 bits con la
           palabra alta primero.
  PZEM-004T v3.0: Peacefair, manual de usuario, apartado del
           protocolo Modbus-RTU (función 04), enteros sin signo con
           la palabra baja primero en los valores de 32 bits.
"""
from __future__ import annotations

import struct
from dataclasses import dataclass


@dataclass(frozen=True)
class Registro:
    nombre: str
    tabla: str          # "bobina", "entrada", "retencion" o "lectura"
    direccion: int      # dirección en la trama, desde 0
    tipo: str = "u16"   # u16, i16, u32 (palabra alta primero),
                        # u32le (palabra baja primero) o f32
    escala: float = 1.0
    unidad: str = ""

    @property
    def n(self) -> int:
        return 2 if self.tipo in ("u32", "u32le", "f32") else 1


# Eastron SDM120-Modbus: registros de entrada (función 04)
SDM120 = [
    Registro("tension", "lectura", 0x0000, "f32", unidad="V"),
    Registro("corriente", "lectura", 0x0006, "f32", unidad="A"),
    Registro("potencia", "lectura", 0x000C, "f32", unidad="W"),
    Registro("frecuencia", "lectura", 0x0046, "f32", unidad="Hz"),
    Registro("energia_importada", "lectura", 0x0048, "f32",
             unidad="kWh"),
]

# Peacefair PZEM-004T v3.0: registros de entrada (función 04)
PZEM004T = [
    Registro("tension", "lectura", 0x0000, "u16", 0.1, "V"),
    Registro("corriente", "lectura", 0x0001, "u32le", 0.001, "A"),
    Registro("potencia", "lectura", 0x0003, "u32le", 0.1, "W"),
    Registro("energia", "lectura", 0x0005, "u32le", 1.0, "Wh"),
    Registro("frecuencia", "lectura", 0x0007, "u16", 0.1, "Hz"),
    Registro("factor_potencia", "lectura", 0x0008, "u16", 0.01),
    Registro("alarma", "lectura", 0x0009, "u16"),
]

# El ESP32 como esclavo (proyecto 54b): mapa diseñado en el capítulo
ESP32_ESCLAVO = [
    Registro("rele1", "bobina", 0),
    Registro("rele2", "bobina", 1),
    Registro("pulsador", "entrada", 0),
    Registro("segundos_encendido", "lectura", 0, "u32", unidad="s"),
    Registro("tension_adc", "lectura", 2, "u16", unidad="mV"),
    Registro("peticiones", "lectura", 3, "u16"),
    Registro("temperatura", "lectura", 4, "i16", 0.1, "°C"),
    Registro("periodo_ms", "retencion", 0, "u16", unidad="ms"),
    Registro("umbral_mv", "retencion", 1, "u16", unidad="mV"),
]

# Límites del periodo de muestreo del 54b (los mismos que el C++)
PERIODO_MIN_MS, PERIODO_MAX_MS = 100, 10000


def a_registros(r: Registro, valor: float) -> list[int]:
    """Valor físico → registros de 16 bits según el tipo del mapa."""
    if r.tipo == "f32":
        alto, bajo = struct.unpack(">HH", struct.pack(">f", valor))
        return [alto, bajo]
    entero = round(valor / r.escala)
    if r.tipo == "i16":
        return [entero & 0xFFFF]
    if r.tipo == "u16":
        return [entero]
    if r.tipo == "u32":
        return [entero >> 16, entero & 0xFFFF]
    if r.tipo == "u32le":
        return [entero & 0xFFFF, entero >> 16]
    raise ValueError(r.tipo)


def de_registros(r: Registro, regs: list[int]) -> float:
    """Registros de 16 bits → valor físico (con su escala)."""
    if r.tipo == "f32":
        crudo = struct.pack(">HH", regs[0], regs[1])
        return struct.unpack(">f", crudo)[0]
    if r.tipo == "i16":
        v = regs[0] - 0x10000 if regs[0] & 0x8000 else regs[0]
    elif r.tipo == "u16":
        v = regs[0]
    elif r.tipo == "u32":
        v = (regs[0] << 16) | regs[1]
    elif r.tipo == "u32le":
        v = (regs[1] << 16) | regs[0]
    else:
        raise ValueError(r.tipo)
    return v * r.escala


def tramo(mapa: list[Registro], tabla: str) -> tuple[int, int]:
    """(primera dirección, cantidad) que cubre todos los registros de
    una tabla: así se leen con una sola petición."""
    rs = [r for r in mapa if r.tabla == tabla]
    a = min(r.direccion for r in rs)
    b = max(r.direccion + r.n for r in rs)
    return a, b - a
