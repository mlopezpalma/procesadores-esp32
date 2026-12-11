"""Uso:
  python -m thread iphc 7e33f30ffaceb1 --origen 00005eef10221100 \
      --destino 00005eef10aabbcc [--contexto0 fd00cafeface1234]
  python -m thread temp fd11:22::1           # GET temp de 49d
  python -m thread luz fd11:22::1 1          # PUT luz de 49d
  python -m thread simulado [--puerto 5683]  # imita a 49d en ::1
"""
from __future__ import annotations

import argparse
import asyncio

from . import coap, simulado
from .sixlowpan import ahorro, cabecera_ipv6, descomprimir


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="python -m thread")
    sub = ap.add_subparsers(dest="orden", required=True)
    s = sub.add_parser("iphc")
    s.add_argument("hex")
    s.add_argument("--origen", required=True, help="MAC (hex)")
    s.add_argument("--destino", required=True, help="MAC (hex)")
    s.add_argument("--contexto0", help="prefijo de malla (8 B hex)")
    s = sub.add_parser("temp")
    s.add_argument("host")
    s = sub.add_parser("luz")
    s.add_argument("host")
    s.add_argument("valor", choices=["0", "1"])
    s = sub.add_parser("simulado")
    s.add_argument("--puerto", type=int, default=coap.PUERTO)
    a = ap.parse_args(argv)
    if a.orden == "iphc":
        ctx = {0: bytes.fromhex(a.contexto0)} if a.contexto0 else {}
        r = descomprimir(bytes.fromhex(a.hex), bytes.fromhex(a.origen),
                         bytes.fromhex(a.destino), ctx)
        for b, que in r.desglose:
            print(f"{b:<24} {que}")
        print(f"origen  {r.origen}\ndestino {r.destino}")
        print(f"saltos {r.saltos} siguiente {r.siguiente} udp {r.udp}")
        print("IPv6 reconstruida:", cabecera_ipv6(r).hex(" "))
        sin, con = ahorro(r)
        print(f"cabeceras: {sin} B sin comprimir, {con} B comprimidas")
    elif a.orden == "temp":
        print(asyncio.run(coap.leer_temp(a.host)))
    elif a.orden == "luz":
        print(asyncio.run(coap.poner_luz(a.host, a.valor == "1")))
    else:
        async def servir():
            await simulado.arrancar("::1", a.puerto)
            print(f"49d simulado en coap://[::1]:{a.puerto}/")
            await asyncio.get_running_loop().create_future()
        asyncio.run(servir())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
