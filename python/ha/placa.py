"""Capítulo 62 — Cliente de la API propia de la placa 62a.

    python -m ha.placa --placa placa-api.local --ficha … estado
    python -m ha.placa --placa placa-api.local --ficha … rele TOGGLE
    python -m ha.placa --placa placa-api.local --ficha … escuchar
"""
from __future__ import annotations

import argparse
import json
import sys
from typing import Iterator

import requests
from websockets.sync.client import connect

VALORES = ("ON", "OFF", "TOGGLE")


class ClientePlaca:
    def __init__(self, host: str, ficha: str, tiempo: float = 5):
        self.host, self.ficha, self.tiempo = host, ficha, tiempo
        self.cab = {"Authorization": f"Bearer {ficha}"}

    def estado(self) -> dict:
        r = requests.get(f"http://{self.host}/api/estado",
                         headers=self.cab, timeout=self.tiempo)
        r.raise_for_status()
        return r.json()

    def rele(self, valor: str) -> dict:
        if valor not in VALORES:
            raise ValueError(f"valor del relé: {valor!r}")
        r = requests.post(f"http://{self.host}/api/rele",
                          data=json.dumps({"estado": valor}),
                          headers=self.cab, timeout=self.tiempo)
        r.raise_for_status()
        return r.json()

    def escuchar(self, tiempo: float | None = None) -> Iterator[dict]:
        """Cada estado que manda la placa por /ws, al momento."""
        with connect(f"ws://{self.host}/ws") as ws:
            ws.send(json.dumps({"tipo": "auth", "ficha": self.ficha}))
            while True:
                m = json.loads(ws.recv(timeout=tiempo))
                if m.get("tipo") == "estado":
                    yield m


def main(args: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--placa", default="placa-api.local")
    p.add_argument("--ficha", required=True)
    p.add_argument("orden", choices=["estado", "rele", "escuchar"])
    p.add_argument("valor", nargs="?", default="TOGGLE")
    o = p.parse_args(args)
    cli = ClientePlaca(o.placa, o.ficha)
    if o.orden == "estado":
        print(cli.estado())
    elif o.orden == "rele":
        print(cli.rele(o.valor))
    else:
        for e in cli.escuchar():
            print(e)
    return 0


if __name__ == "__main__":
    sys.exit(main())
