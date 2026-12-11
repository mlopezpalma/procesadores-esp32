"""Receptor de consola de la cámara 76a: guarda las fotos en el PC y
escribe los eventos. Usa el mismo modelo que la aplicación de
escritorio.

    python -m vigilancia.receptor --host 192.168.1.10
"""
from __future__ import annotations

import argparse

import paho.mqtt.client as mqtt

from . import protocolo as P
from .modelo import ModeloVigilancia


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--host", default="127.0.0.1")
    ap.add_argument("--puerto", type=int, default=1883)
    ap.add_argument("--carpeta", default="fotos-75")
    ap.add_argument("--dias", type=int, default=7)
    a = ap.parse_args()
    m = ModeloVigilancia(a.carpeta, a.dias)
    for d in m.purgar():
        print("caducada:", d)
    c = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
    c.on_connect = lambda c, u, f, r, p: c.subscribe(P.SUSCRIPCION, 1)

    def mensaje(c, u, msg):
        linea = m.procesar(msg.topic, msg.payload)
        if linea:
            print(linea)

    c.on_message = mensaje
    c.connect(a.host, a.puerto)
    c.loop_forever()


if __name__ == "__main__":
    main()
