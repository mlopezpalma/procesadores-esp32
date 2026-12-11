"""Imagen de actualización OTA de Zigbee (capítulo 48).

Envuelve un firmware.bin en el formato de archivo OTA de la ZCL: una
cabecera de 56 octetos y un subelemento con la etiqueta 0x0000
(«imagen de actualización»). El servidor OTA (el coordinador o Zigbee2MQTT) solo
ofrece la imagen a un cliente si coinciden el fabricante y el tipo de
imagen, y si la versión es mayor que la que lleva.

Fuentes:
- Disposición de la cabecera: identificador 0x0BEEF11E, versión de
  cabecera 0x0100, longitud 56, control, fabricante, tipo, versión de
  archivo, versión de pila, cadena de 32 octetos y tamaño total;
  subelemento con etiqueta de 2 y longitud de 4 octetos. Así la escribe
  zigbee-herdsman-converters 26.139.0 (lib/lumi.js,
  buildW600WeeklyScheduleImage) y la lee Zigbee2MQTT.
- Valores por defecto del cliente del núcleo 3.3.13: fabricante 0x1001,
  tipo 0x1011 y bloques de hasta 223 B (ZigbeeEP.h, addOTAClient).
- La versión de pila 0x0002 (ZigBee PRO) es la habitual en las
  imágenes de ejemplo; compruébala en la tabla de la ZCL.
"""
from __future__ import annotations

import struct
from dataclasses import dataclass

IDENTIFICADOR = 0x0BEEF11E
VERSION_CABECERA = 0x0100
LONGITUD_CABECERA = 56
ETIQUETA_IMAGEN = 0x0000
FORMATO = "<IHHHHHIH32sI"      # 4+2+2+2+2+2+4+2+32+4 = 56 octetos


@dataclass
class CabeceraOTA:
    fabricante: int
    tipo: int
    version: int
    pila: int
    texto: str
    tamano: int


def construir(firmware: bytes, fabricante: int = 0x1001,
              tipo: int = 0x1011, version: int = 0x01010101,
              texto: str = "Libro ESP32 OTA",
              pila: int = 0x0002) -> bytes:
    """Archivo OTA con un único subelemento: el firmware."""
    cadena = texto.encode("ascii")
    if len(cadena) > 32:
        raise ValueError("la cadena tiene 32 octetos como mucho")
    total = LONGITUD_CABECERA + 6 + len(firmware)
    cab = struct.pack(FORMATO, IDENTIFICADOR, VERSION_CABECERA,
                      LONGITUD_CABECERA, 0x0000, fabricante, tipo,
                      version, pila, cadena.ljust(32, b"\x00"), total)
    assert len(cab) == LONGITUD_CABECERA
    sub = struct.pack("<HI", ETIQUETA_IMAGEN, len(firmware))
    return cab + sub + firmware


def leer(archivo: bytes) -> tuple[CabeceraOTA, bytes]:
    """Comprueba la cabecera y devuelve (cabecera, firmware)."""
    if len(archivo) < LONGITUD_CABECERA + 6:
        raise ValueError("archivo demasiado corto")
    (ident, vcab, lcab, _ctrl, fab, tipo, ver, pila, cad,
     total) = struct.unpack_from(FORMATO, archivo)
    if ident != IDENTIFICADOR or vcab != VERSION_CABECERA:
        raise ValueError("no es un archivo OTA de Zigbee")
    if total != len(archivo):
        raise ValueError("el tamaño de la cabecera no coincide")
    etiqueta, largo = struct.unpack_from("<HI", archivo, lcab)
    if etiqueta != ETIQUETA_IMAGEN or lcab + 6 + largo != total:
        raise ValueError("subelemento de imagen incorrecto")
    firmware = archivo[lcab + 6:]
    texto = cad.rstrip(b"\x00").decode("ascii")
    return CabeceraOTA(fab, tipo, ver, pila, texto, total), firmware


def bloques(tamano: int, bloque: int = 223) -> int:
    """Número de bloques Image Block que pide el cliente."""
    return -(-tamano // bloque)


if __name__ == "__main__":
    import argparse
    from pathlib import Path
    ap = argparse.ArgumentParser(
        description="Envuelve firmware.bin en un archivo OTA de Zigbee")
    ap.add_argument("firmware", type=Path)
    ap.add_argument("salida", type=Path)
    num = lambda s: int(s, 0)  # noqa: E731  (admite 0x…)
    ap.add_argument("--version", type=num, default=0x01010101)
    ap.add_argument("--fabricante", type=num, default=0x1001)
    ap.add_argument("--tipo", type=num, default=0x1011)
    a = ap.parse_args()
    fw = a.firmware.read_bytes()
    a.salida.write_bytes(construir(fw, a.fabricante, a.tipo, a.version))
    print(f"{a.salida}: {a.salida.stat().st_size} B, "
          f"versión 0x{a.version:08X}")
