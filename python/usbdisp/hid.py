"""Informes HID de los proyectos 56a y 56b (capítulo 56).

El núcleo 3.3.13 junta todos los dispositivos HID en una interfaz y
antepone a cada informe su identificador (enum de USBHID.h):
1 teclado, 2 ratón, 3 mando. Formatos (hid.h de TinyUSB):
  teclado: modificadores, reservado, 6 códigos de tecla   (8 B)
  ratón:   botones, x, y, rueda, desplazamiento (int8)    (5 B)
  mando:   x, y, z, rz, rx, ry (int8), hat, botones (u32) (11 B)

En Linux, el controlador hidraw entrega los informes tal cual:
    python -m usbdisp.hid /dev/hidraw3
(con la regla udev del capítulo, o con sudo). En Windows y macOS
hace falta la biblioteca hidapi.
"""
from __future__ import annotations

import struct
import sys

ID_TECLADO, ID_RATON, ID_MANDO = 1, 2, 3
MODIFICADORES = ["Ctrl izq.", "Mayús izq.", "Alt izq.", "GUI izq.",
                 "Ctrl der.", "Mayús der.", "AltGr", "GUI der."]
# Tabla 10 de HID Usage Tables (página 0x07), solo lo necesario aquí
TECLAS = {**{0x04 + i: chr(ord("a") + i) for i in range(26)},
          **{0x1E + i: str((i + 1) % 10) for i in range(10)},
          0x28: "Intro", 0x2C: "Espacio", 0x2A: "Retroceso",
          0x2B: "Tab", 0x29: "Esc", 0x33: "ñ (distribución ES)"}


def teclado(datos: bytes) -> dict:
    mod, _, *codigos = struct.unpack("<BB6B", datos[:8])
    return {"tipo": "teclado",
            "modificadores": [n for k, n in enumerate(MODIFICADORES)
                              if mod >> k & 1],
            "teclas": [TECLAS.get(c, hex(c)) for c in codigos if c]}


def raton(datos: bytes) -> dict:
    b, x, y, rueda, pan = struct.unpack("<Bbbbb", datos[:5])
    return {"tipo": "ratón", "izq": bool(b & 1), "der": bool(b & 2),
            "centro": bool(b & 4), "dx": x, "dy": y, "rueda": rueda,
            "pan": pan}


def mando(datos: bytes) -> dict:
    x, y, z, rz, rx, ry, hat, bot = struct.unpack("<6bBI", datos[:11])
    return {"tipo": "mando", "x": x, "y": y, "z": z, "rz": rz,
            "rx": rx, "ry": ry, "hat": hat,
            "botones": [k for k in range(32) if bot >> k & 1]}


def informe(datos: bytes) -> dict:
    """Informe con su identificador delante, como llega por hidraw."""
    if not datos:
        raise ValueError("informe vacío")
    ident, cuerpo = datos[0], datos[1:]
    largo = {ID_TECLADO: 8, ID_RATON: 5, ID_MANDO: 11}.get(ident)
    if largo is None:
        return {"tipo": f"id {ident}", "bytes": cuerpo.hex(" ")}
    if len(cuerpo) < largo:
        raise ValueError(f"informe {ident} corto: {len(cuerpo)} B")
    return {ID_TECLADO: teclado, ID_RATON: raton,
            ID_MANDO: mando}[ident](cuerpo)


def main(argv: list[str] | None = None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    if not argv:
        print(__doc__)
        return 1
    with open(argv[0], "rb", buffering=0) as f:   # bloquea por informe
        while True:
            print(informe(f.read(64)))


if __name__ == "__main__":
    sys.exit(main())
