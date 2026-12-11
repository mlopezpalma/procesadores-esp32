"""Conjunto de descriptores Microsoft OS 2.0 para WinUSB (cap. 56).

Construye y analiza los mismos bytes que construirMsos() del
proyecto 56f. Estructura (Microsoft OS 2.0 Descriptors
Specification; códigos de tipo en tusb_types.h de TinyUSB):

  cabecera del conjunto     10 B  tipo 0x00
  subconjunto configuración  8 B  tipo 0x01
  subconjunto función        8 B  tipo 0x02  (primera interfaz)
  ID compatible             20 B  tipo 0x03  «WINUSB»
  propiedad del registro     n B  tipo 0x04  DeviceInterfaceGUIDs

    python -m usbdisp.msos20 {GUID}     # imprime los bytes
"""
from __future__ import annotations

import re
import struct
import sys
from pathlib import Path

WIN81 = 0x06030000            # versión mínima de Windows: 8.1
REG_MULTI_SZ = 7              # tipo de dato del registro
TIPOS = {0: "cabecera", 1: "configuración", 2: "función",
         3: "ID compatible", 4: "propiedad del registro"}


def utf16z(texto: str) -> bytes:
    """Texto en UTF-16LE terminado en 0."""
    return texto.encode("utf-16-le") + b"\0\0"


def construir(guid: str, interfaz: int = 0) -> bytes:
    """Conjunto completo para una función que empieza en `interfaz`."""
    nombre = utf16z("DeviceInterfaceGUIDs")
    valor = utf16z(guid) + b"\0\0"           # multicadena: doble 0
    prop = struct.pack("<HHH", 0, 4, REG_MULTI_SZ)
    prop += struct.pack("<H", len(nombre)) + nombre
    prop += struct.pack("<H", len(valor)) + valor
    prop = struct.pack("<H", len(prop)) + prop[2:]
    compat = struct.pack("<HH", 20, 3) + b"WINUSB".ljust(8, b"\0")
    compat += bytes(8)                        # sub-compatible ID
    funcion = compat + prop
    funcion = struct.pack("<HHBBH", 8, 2, interfaz, 0,
                          8 + len(funcion)) + funcion
    config = struct.pack("<HHBBH", 8, 1, 0, 0,
                         8 + len(funcion)) + funcion
    total = 10 + len(config)
    return struct.pack("<HHIH", 10, 0, WIN81, total) + config


def analizar(datos: bytes) -> list[dict]:
    """Recorre el conjunto y devuelve un registro por descriptor."""
    salida, i = [], 0
    while i + 4 <= len(datos):
        largo, tipo = struct.unpack_from("<HH", datos, i)
        if largo < 4 or i + largo > len(datos):
            raise ValueError(f"descriptor roto en el byte {i}")
        d = {"pos": i, "largo": largo,
             "tipo": TIPOS.get(tipo, hex(tipo))}
        if tipo == 0:
            d["windows"], d["total"] = struct.unpack_from(
                "<IH", datos, i + 4)
            if d["total"] != len(datos):
                raise ValueError("wTotalLength no coincide")
        elif tipo == 3:
            d["id"] = datos[i + 4:i + 12].rstrip(b"\0").decode()
        elif tipo == 4:
            _, n = struct.unpack_from("<HH", datos, i + 4)
            d["nombre"] = datos[i + 8:i + 8 + n].decode(
                "utf-16-le").rstrip("\0")
            m = struct.unpack_from("<H", datos, i + 8 + n)[0]
            v = datos[i + 10 + n:i + 10 + n + m].decode("utf-16-le")
            d["valores"] = [s for s in v.split("\0") if s]
        # en los subconjuntos, wLength = 8 (solo su cabecera): los
        # descriptores que contienen vienen justo detrás
        i += largo
        salida.append(d)
    return salida


def de_fuente(ruta: Path) -> dict:
    """GUID y largo anunciado que declara el main.cpp de 56f."""
    texto = Path(ruta).read_text(encoding="utf-8")
    guid = re.search(r'GUID\[\]\s*=\s*"([^"]+)"', texto).group(1)
    largo = re.search(r"LARGO_MSOS\s*=\s*(0x[0-9A-Fa-f]+)", texto)
    return {"guid": guid, "largo": int(largo.group(1), 16)}


def main(argv: list[str] | None = None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    guid = argv[0] if argv else "{37415076-49AB-4F0D-B93F-4C4E9D39987A}"
    datos = construir(guid)
    print(f"{len(datos)} bytes (0x{len(datos):02X})")
    for k in range(0, len(datos), 16):
        print(" ".join(f"{b:02X}" for b in datos[k:k + 16]))
    for d in analizar(datos):
        print(d)
    return 0


if __name__ == "__main__":
    sys.exit(main())
