"""Línea de órdenes: decodifica un CSV exportado de PulseView.

    python -m decodificadores uart captura.csv --baudios 115200
    python -m decodificadores i2c captura.csv
    python -m decodificadores spi captura.csv --modo 3
    python -m decodificadores onewire captura.csv --canal D0=DQ
    python -m decodificadores i2s captura.csv --formato philips --bits 24 --ranura 32
    python -m decodificadores can captura.csv --baudios 500000 --canal D0=RX
    python -m decodificadores dshot captura.csv --modo 600 --canal D0=DSHOT
    python -m decodificadores modbus captura.csv --baudios 9600 --paridad par --canal D0=RO

Los canales del CSV deben llamarse como pide el decodificador
(TX, SDA/SCL, CS/SCLK/MOSI/MISO) o renombrarse con --canal.
"""
from __future__ import annotations

import argparse
import sys

from . import DECODIFICADORES, errores, leer_csv
from .modbus_rtu import texto_trama


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="decodificadores")
    p.add_argument("bus", choices=sorted(DECODIFICADORES))
    p.add_argument("csv")
    p.add_argument("--fs", type=float, help="muestras/s si el CSV "
                   "no lo dice")
    p.add_argument("--baudios", type=float, default=115200)
    p.add_argument("--paridad", choices=["par", "impar"])
    p.add_argument("--modo", type=int, default=0)
    p.add_argument("--formato", default="philips",
                   choices=["philips", "msb", "pcm"])
    p.add_argument("--bits", type=int, default=16)
    p.add_argument("--ranura", type=int, help="relojes por ranura")
    p.add_argument("--ranuras", type=int, default=2)
    p.add_argument("--canal", action="append", default=[],
                   metavar="CSV=BUS", help="renombra un canal, "
                   "p. ej. D0=TX")
    a = p.parse_args(argv)
    traza = leer_csv(a.csv, a.fs)
    for par in a.canal:
        viejo, nuevo = par.split("=")
        traza.canales[nuevo] = traza.canales.pop(viejo)
    if a.bus == "uart":
        dec = DECODIFICADORES["uart"](a.baudios, paridad=a.paridad)
    elif a.bus == "spi":
        dec = DECODIFICADORES["spi"](a.modo)
    elif a.bus == "onewire":
        dec = DECODIFICADORES["onewire"]()
    elif a.bus == "i2s":
        dec = DECODIFICADORES["i2s"](a.formato, a.bits,
                                     ancho_ranura=a.ranura,
                                     ranuras=a.ranuras)
    elif a.bus == "can":
        dec = DECODIFICADORES["can"](a.baudios)
    elif a.bus == "dshot":
        dec = DECODIFICADORES["dshot"](a.modo if a.modo in (150, 300, 600, 1200) else 600)
    elif a.bus == "modbus":
        dec = DECODIFICADORES["modbus"](a.baudios, paridad=a.paridad)
    elif a.bus in ("nec", "ws2812", "usb", "tm1637"):
        dec = DECODIFICADORES[a.bus]()   # canales IR, DIN y D+/D-
    else:
        dec = DECODIFICADORES["i2c"]()
    eventos = dec.decodificar(traza)
    for e in eventos:
        print(texto_trama(e) if e.tipo == "trama" else e)
    n_err = len(errores(eventos))
    print(f"{len(eventos)} eventos, {n_err} con error")
    return 1 if n_err else 0


if __name__ == "__main__":
    sys.exit(main())
