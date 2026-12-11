"""Solución del ejercicio 14 del capítulo 42: perdidos y repetidos.

Cuenta, por cada placa, los mensajes que faltan y los que llegan dos
veces a partir del número de secuencia «n» de la carga JSON. Si «n»
vuelve a 1, la placa se reinició: se empieza a contar de nuevo.

    python perdidas.py --broker 127.0.0.1 --filtro 'libro/+/temperatura'
"""
from __future__ import annotations

import argparse
import json

import paho.mqtt.client as mqtt


class Contador:
    def __init__(self):
        self.ultimo: dict[str, int] = {}
        self.perdidos: dict[str, int] = {}
        self.repetidos: dict[str, int] = {}
        self.reinicios: dict[str, int] = {}

    def anotar(self, tema: str, n: int) -> None:
        u = self.ultimo.get(tema)
        for d in (self.perdidos, self.repetidos, self.reinicios):
            d.setdefault(tema, 0)
        if u is None:
            pass
        elif n == 1 and u > 1:
            self.reinicios[tema] += 1   # la placa arrancó de nuevo
        elif n <= u:
            self.repetidos[tema] += 1         # duplicado (QoS 1)
            return                            # no retrocede la cuenta
        elif n > u + 1:
            self.perdidos[tema] += n - u - 1
        self.ultimo[tema] = n


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--broker", default="127.0.0.1")
    ap.add_argument("--filtro", default="libro/+/temperatura")
    a = ap.parse_args()
    cont = Contador()

    def al_recibir(cli, datos, msg):
        try:
            n = int(json.loads(msg.payload)["n"])
        except (ValueError, KeyError, TypeError):
            return
        cont.anotar(msg.topic, n)
        print(f"{msg.topic} n={n} perdidos={cont.perdidos[msg.topic]} "
              f"repetidos={cont.repetidos[msg.topic]}")

    c = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
    c.on_connect = lambda cli, d, f, rc, p: cli.subscribe(a.filtro, 1)
    c.on_message = al_recibir
    c.connect(a.broker)
    c.loop_forever()


if __name__ == "__main__":
    main()
