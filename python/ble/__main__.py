"""Uso:
  python -m ble decodificar 0201060aff4c00...    # una lista AD en hex
  python -m ble serie /dev/ttyUSB0               # lee el escáner 45a
  python -m ble escanear [--segundos 5]          # bleak
  python -m ble sensor [--segundos 10] [--led 1] # conecta con 45b
  python -m ble caudal [--segundos 10]           # mide 46j
"""
from __future__ import annotations

import argparse
import asyncio
import sys

from .ad import ErrorAD, decodificar, flags_texto, leer_linea_escaner


def mostrar(ad: dict) -> str:
    partes = []
    if "flags" in ad:
        partes.append("flags=" + "|".join(flags_texto(ad["flags"])))
    for k in ("nombre", "nombre_abreviado", "tx_dbm", "apariencia"):
        if k in ad:
            partes.append(f"{k}={ad[k]}")
    if ad["uuids16"]:
        partes.append("uuid16=" + ",".join(f"0x{u:04X}"
                                           for u in ad["uuids16"]))
    if ad["uuids128"]:
        partes.append("uuid128=" + ",".join(ad["uuids128"]))
    for u, v in ad["servicio"].items():
        partes.append(f"servicio[0x{u:04X}]={v.hex()}")
    for c, v in ad["fabricante"].items():
        partes.append(f"fabricante[0x{c:04X}]={v.hex()}")
    return " ".join(partes)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="python -m ble")
    sub = ap.add_subparsers(dest="orden", required=True)
    sub.add_parser("decodificar").add_argument("hex")
    s = sub.add_parser("serie")
    s.add_argument("puerto")
    s.add_argument("--baudios", type=int, default=115200)
    for nombre in ("escanear", "sensor", "caudal"):
        p = sub.add_parser(nombre)
        p.add_argument("--segundos", type=float, default=10.0)
        if nombre == "sensor":
            p.add_argument("--led", type=int, choices=(0, 1))
    x = ap.parse_args(argv)
    try:
        if x.orden == "decodificar":
            print(mostrar(decodificar(bytes.fromhex(x.hex))))
        elif x.orden == "serie":
            import serial  # pyserial 3.5
            with serial.Serial(x.puerto, x.baudios, timeout=1) as p:
                for crudo in p:
                    texto = crudo.decode(errors="replace")
                    r = leer_linea_escaner(texto)
                    if r:
                        print(r["direccion"], r["rssi"],
                              mostrar(r["ad"]))
        elif x.orden == "escanear":
            from .cliente import escanear
            for fila in asyncio.run(escanear(x.segundos)):
                print(*fila)
        elif x.orden == "sensor":
            from .cliente import sensor_45b
            print(asyncio.run(sensor_45b(x.segundos, x.led)))
        else:
            from .cliente import caudal_46j
            c = asyncio.run(caudal_46j(x.segundos))
            print(f"{c.kbit_s():.1f} kbit/s, {c.bloques} bloques, "
                  f"{c.perdidos} perdidos")
    except (ErrorAD, ValueError, RuntimeError) as e:
        print("error:", e, file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        pass
    return 0


if __name__ == "__main__":
    sys.exit(main())
