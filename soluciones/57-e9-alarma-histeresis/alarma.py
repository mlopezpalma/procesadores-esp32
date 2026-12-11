"""Solución 57.9 — Alarma de temperatura con histéresis.

Avisa cuando la temperatura supera `alta` y no vuelve a avisar hasta
que baja de `baja` (alta > baja): sin histéresis, un valor que oscila
alrededor del umbral daría un aviso en cada medida.

    python alarma.py serie:auto --alta 45 --baja 43
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "python"))
from esp32pc import Medida, conectar  # noqa: E402


class Alarma:
    def __init__(self, alta: float, baja: float):
        if not baja < alta:
            raise ValueError("hace falta baja < alta")
        self.alta, self.baja, self.activa = alta, baja, False

    def nueva(self, m: Medida) -> str | None:
        """«ALARMA», «fin» o None si no cambia nada."""
        if m.temp is None:
            return None
        if not self.activa and m.temp > self.alta:
            self.activa = True
            return "ALARMA"
        if self.activa and m.temp < self.baja:
            self.activa = False
            return "fin"
        return None


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("url")
    ap.add_argument("--alta", type=float, default=45.0)
    ap.add_argument("--baja", type=float, default=43.0)
    a = ap.parse_args(argv)
    alarma = Alarma(a.alta, a.baja)
    with conectar(a.url) as t:
        for m in t.medidas():
            aviso = alarma.nueva(m)
            if aviso:
                print(f"{aviso}: {m.temp:.2f} °C (t = {m.t_ms} ms)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
