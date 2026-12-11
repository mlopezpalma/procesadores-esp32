"""Uso:
  python -m matter codigos [--disc 3840] [--pin 20202021]
                           [--vid 0xFFF1] [--pid 0x8000]
  python -m matter leer MT:Y.K9042C00KA0648G00
  python -m matter leer 34970112332
"""
from __future__ import annotations

import argparse

from .onboarding import (BLE, Carga, agrupar, codigo_manual,
                         leer_codigo_manual, leer_qr, qr)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="python -m matter")
    sub = ap.add_subparsers(dest="orden", required=True)
    s = sub.add_parser("codigos")
    s.add_argument("--disc", type=lambda x: int(x, 0), default=3840)
    s.add_argument("--pin", type=int, default=20202021)
    s.add_argument("--vid", type=lambda x: int(x, 0), default=0xFFF1)
    s.add_argument("--pid", type=lambda x: int(x, 0), default=0x8000)
    s.add_argument("--descubrimiento", type=int, default=BLE)
    sub.add_parser("leer").add_argument("texto")
    a = ap.parse_args(argv)
    if a.orden == "codigos":
        c = Carga(a.disc, a.pin, a.vid, a.pid, a.descubrimiento)
        m = codigo_manual(c)
        print(f"QR:     {qr(c)}")
        print(f"manual: {m}  ({agrupar(m)})")
    elif a.texto.startswith("MT:"):
        print(leer_qr(a.texto))
    else:
        print(leer_codigo_manual(a.texto))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
