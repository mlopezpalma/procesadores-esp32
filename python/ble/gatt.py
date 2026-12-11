"""Formatos GATT del capítulo 46 y del servicio propio del 45.

Fuentes: Assigned Numbers del Bluetooth SIG (UUID de 16 bits) y GATT
Specification Supplement (formatos): «All fields in a characteristic
or descriptor are little endian unless otherwise stated».
"""
from __future__ import annotations

from .ad import uuid16_a_128

# Servicios y características del SIG usados en el libro.
SERVICIOS = {0x180A: "Device Information", 0x180D: "Heart Rate",
             0x180F: "Battery", 0x181A: "Environmental Sensing"}
CARACTERISTICAS = {0x2A19: "Battery Level",
                   0x2A37: "Heart Rate Measurement",
                   0x2A38: "Body Sensor Location",
                   0x2A6D: "Pressure", 0x2A6E: "Temperature",
                   0x2A6F: "Humidity"}
CCCD = 0x2902   # Client Characteristic Configuration

BATERIA = uuid16_a_128(0x2A19)
PULSO = uuid16_a_128(0x2A37)
TEMPERATURA = uuid16_a_128(0x2A6E)
HUMEDAD = uuid16_a_128(0x2A6F)

# Servicio propio de los proyectos 45b, 46j y 46k (128 bits).
_RAIZ = "-3478-44b5-bdd8-4504c75dd66f"
SERVICIO_FABRICA = "e0e50001" + _RAIZ
CAR_TEMP = "e0e50002" + _RAIZ
CAR_LED = "e0e50003" + _RAIZ
CAR_RELE = "e0e50004" + _RAIZ
CAR_CAUDAL = "e0e50005" + _RAIZ
CAR_MUESTRAS = "e0e50006" + _RAIZ


def pulso(datos: bytes) -> dict:
    """Heart Rate Measurement (0x2A37): flags y campos opcionales.

    bit 0: pulso en uint16 (si no, uint8); bits 1-2: contacto con la
    piel; bit 3: energía gastada (uint16, J); bit 4: intervalos RR
    (uint16 en 1/1024 s, tantos como quepan).
    """
    if len(datos) < 2:
        raise ValueError("Heart Rate Measurement: al menos 2 B")
    f, i = datos[0], 1
    if f & 0x01:
        ppm = int.from_bytes(datos[1:3], "little")
        i = 3
    else:
        ppm = datos[1]
        i = 2
    r = {"ppm": ppm, "contacto": {0b00: None, 0b01: None,
                                  0b10: False, 0b11: True}[f >> 1 & 3]}
    if f & 0x08:
        r["energia_j"] = int.from_bytes(datos[i:i + 2], "little")
        i += 2
    if f & 0x10:
        r["rr_s"] = [int.from_bytes(datos[k:k + 2], "little") / 1024
                     for k in range(i, len(datos) - 1, 2)]
    return r


def temperatura(datos: bytes) -> float | None:
    """Temperature 0x2A6E y la característica 45b: sint16, 0,01 °C.

    0x8000 (-32768) significa «valor desconocido».
    """
    v = int.from_bytes(datos[:2], "little", signed=True)
    return None if v == -0x8000 else v / 100


def humedad(datos: bytes) -> float | None:
    """Humidity 0x2A6F: uint16 en 0,01 %; 0xFFFF = desconocido."""
    v = int.from_bytes(datos[:2], "little")
    return None if v == 0xFFFF else v / 100


def bateria(datos: bytes) -> int:
    """Battery Level 0x2A19: uint8, 0 a 100 %."""
    if len(datos) != 1 or datos[0] > 100:
        raise ValueError("Battery Level: 1 B entre 0 y 100")
    return datos[0]
