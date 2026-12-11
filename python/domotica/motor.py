"""Ejecuta las reglas de reglas.py contra Zigbee2MQTT (capítulo 74).

    python -m domotica.motor --host 192.168.1.10

Cada estado nuevo del sensor o de la luz pasa por las reglas; cada
10 s, el reloj. Las órdenes van a zigbee2mqtt/<aparato>/set y los
avisos, en JSON, a domotica/avisos, que puede leer Home Assistant,
Node-RED o la aplicación de escritorio.
"""
from __future__ import annotations

import json
import threading
from datetime import datetime

from zigbee.z2m import Zigbee2MQTT

from . import casa
from .reglas import Accion, Reglas


class Motor:
    def __init__(self, z: Zigbee2MQTT, reglas: Reglas | None = None,
                 reloj=datetime.now):
        self.z, self.reglas, self.ahora = z, reglas or Reglas(), reloj
        self.avisos: list[str] = []
        self._cerrojo = threading.Lock()   # paho y el reloj, a la vez
        for nombre in (casa.SENSOR, casa.LUZ):
            z.al_cambiar(nombre, lambda c, n=nombre: self._estado(n, c))

    def _estado(self, nombre: str, carga: dict) -> None:
        with self._cerrojo:
            acc = self.reglas.estado(nombre, carga, self.ahora())
            self.ejecutar(acc)

    def latido(self) -> None:
        with self._cerrojo:
            self.ejecutar(self.reglas.reloj(self.ahora()))

    def ejecutar(self, acciones: list[Accion]) -> None:
        for a in acciones:
            if a.tipo == "poner":
                self.z.poner(a.destino, **a.datos)
            elif a.tipo == "aviso":
                self.avisos.append(a.datos)
                carga = {"texto": a.datos,
                         "hora": self.ahora().isoformat()}
                self.z.c.publish(casa.AVISOS, json.dumps(
                    carga, ensure_ascii=False), qos=1)


if __name__ == "__main__":
    import argparse
    import time
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--host", default="127.0.0.1")
    ap.add_argument("--puerto", type=int, default=1883)
    a = ap.parse_args()
    m = Motor(Zigbee2MQTT(a.host, a.puerto, casa.BASE))
    while True:
        time.sleep(10)
        m.latido()
