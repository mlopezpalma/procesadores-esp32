"""Termómetros Xiaomi LYWSD03MMC con el firmware pvvx/ATC (cap. 46).

El firmware (github.com/pvvx/ATC_MiThermometer, README, «Bluetooth
Advertising Formats») pone las medidas en los datos del servicio
0x181A. Hay dos formatos sin cifrar que se distinguen por la longitud:

- «custom» de pvvx (estructura AD de 19 B, todo little-endian):
  MAC[6] (byte bajo primero), temperatura int16 en 0,01 °C, humedad
  uint16 en 0,01 %, tensión de la pila uint16 en mV, nivel de pila
  uint8 en %, contador uint8 y flags uint8.
- «atc1441» (estructura de 16 B, big-endian según el modelo
  python-interface/atc_mi_interface/atc_mi_construct.py del mismo
  repositorio): MAC[6] en orden normal, temperatura int16 en 0,1 °C,
  humedad uint8 en %, pila uint8 en %, pila uint16 en mV y contador.
"""
from __future__ import annotations

from dataclasses import dataclass

SERVICIO = 0x181A

# Bits de flags del formato pvvx (README de pvvx).
FLAGS_PVVX = {0: "contacto reed", 1: "salida GPIO_TRG",
              2: "GPIO_TRG por umbral", 3: "disparo por temperatura",
              4: "disparo por humedad"}


class ErrorTermometro(ValueError):
    pass


@dataclass(frozen=True)
class Medida:
    formato: str
    mac: str
    temperatura: float   # °C
    humedad: float       # %
    mv: int              # tensión de la pila
    pila: int            # %
    contador: int
    flags: int = 0


def _mac(b: bytes) -> str:
    return ":".join(f"{x:02X}" for x in b)


def decodificar(datos: bytes) -> Medida:
    """Datos del servicio 0x181A SIN el UUID (13 o 15 bytes)."""
    if len(datos) == 15:                      # pvvx, little-endian
        return Medida(
            "pvvx", _mac(datos[5::-1]),
            int.from_bytes(datos[6:8], "little", signed=True) / 100,
            int.from_bytes(datos[8:10], "little") / 100,
            int.from_bytes(datos[10:12], "little"),
            datos[12], datos[13], datos[14])
    if len(datos) == 13:                      # atc1441, big-endian
        return Medida(
            "atc1441", _mac(datos[0:6]),
            int.from_bytes(datos[6:8], "big", signed=True) / 10,
            float(datos[8]),
            int.from_bytes(datos[10:12], "big"),
            datos[9], datos[12])
    raise ErrorTermometro(f"{len(datos)} B: ni pvvx (15) ni atc1441 "
                          "(13); ¿formato cifrado o BTHome?")


def construir_pvvx(m: Medida) -> bytes:
    """Lo contrario de decodificar() para el formato pvvx."""
    mac = bytes.fromhex(m.mac.replace(":", ""))[::-1]
    return (mac + round(m.temperatura * 100).to_bytes(2, "little",
                                                      signed=True)
            + round(m.humedad * 100).to_bytes(2, "little")
            + m.mv.to_bytes(2, "little")
            + bytes([m.pila, m.contador, m.flags]))


def construir_atc1441(m: Medida) -> bytes:
    mac = bytes.fromhex(m.mac.replace(":", ""))
    return (mac + round(m.temperatura * 10).to_bytes(2, "big",
                                                     signed=True)
            + bytes([round(m.humedad), m.pila])
            + m.mv.to_bytes(2, "big") + bytes([m.contador]))
