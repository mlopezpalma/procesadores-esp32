"""Zigbee2MQTT simulado con los tres aparatos del capítulo 74.

Amplía el puente simulado del capítulo 48 (zigbee.z2m_simulado) con
lo que necesita la puesta en marcha: aparatos recién unidos con su
nombre por defecto (la dirección IEEE), y las peticiones
device/rename y device/bind. pulsar() imita al interruptor 74c: si
está enlazado con la luz, la luz cambia sin pasar por el puente,
como en la red de verdad; Z2M solo se entera por el informe de la
luz. No habla Zigbee: es un doble de pruebas del lado MQTT.
"""
from __future__ import annotations

import json

from zigbee.z2m_simulado import PuenteSimulado

from . import casa

IEEE = {"LibroSensor73a": "0x404ccafffe0073a1",
        "LibroLuz73b": "0x404ccafffe0073b1",
        "LibroInterruptor73c": "0x404ccafffe0073c1"}
TIPO = {"LibroSensor73a": "EndDevice", "LibroLuz73b": "Router",
        "LibroInterruptor73c": "EndDevice"}


class CasaSimulada(PuenteSimulado):
    def __init__(self, puerto: int, nombrados: bool = True):
        super().__init__(puerto, casa.BASE)
        self.enlaces: set[tuple[str, str]] = set()
        self.disp = [{"friendly_name": "Coordinator",
                      "type": "Coordinator",
                      "ieee_address": "0x00124b0000000001"}]
        self.estados = {}
        for modelo, nombre in casa.MODELOS.items():
            n = nombre if nombrados else IEEE[modelo]
            self.disp.append({"friendly_name": n, "model_id": modelo,
                              "ieee_address": IEEE[modelo],
                              "type": TIPO[modelo]})
            self.estados[n] = {}
        self.estados[self._n(casa.SENSOR)].update(
            temperature=21.0, humidity=50.0, contact=True, battery=100)
        self.estados[self._n(casa.LUZ)].update(state="OFF",
                                               brightness=254)
        self._pub("bridge/devices", self.disp, retener=True)

    def _n(self, nombre: str) -> str:
        """Nombre actual del aparato que se llamará «nombre»."""
        modelo = next(m for m, n in casa.MODELOS.items() if n == nombre)
        return next(d["friendly_name"] for d in self.disp
                    if d.get("model_id") == modelo)

    def _mensaje(self, cliente, datos, m):
        tema = m.topic[len(self.base) + 1:]
        if tema not in ("bridge/request/device/rename",
                        "bridge/request/device/bind"):
            return super()._mensaje(cliente, datos, m)
        c = json.loads(m.payload)
        orden = tema.rsplit("/", 2)[-2] + "/" + tema.rsplit("/", 1)[-1]
        nombres = {d["friendly_name"] for d in self.disp} | \
            {d["ieee_address"] for d in self.disp}
        if orden == "device/rename" and c.get("from") in nombres:
            d = next(d for d in self.disp
                     if c["from"] in (d["friendly_name"],
                                      d["ieee_address"]))
            self.estados[c["to"]] = self.estados.pop(d["friendly_name"])
            d["friendly_name"] = c["to"]
            r = {"data": {"from": c["from"], "to": c["to"]},
                 "status": "ok"}
            self._pub("bridge/devices", self.disp, retener=True,
                      esperar=False)
        elif orden == "device/bind" and {c.get("from"), c.get("to")} \
                <= nombres:
            self.enlaces.add((c["from"], c["to"]))
            r = {"data": {"from": c["from"], "to": c["to"],
                          "clusters": c.get("clusters", ["genOnOff"]),
                          "failed": []}, "status": "ok"}
        else:
            r = {"data": {}, "status": "error",
                 "error": f"{orden}: aparato desconocido"}
        r["transaction"] = c.get("transaction")
        self._pub(f"bridge/response/{orden}", r, esperar=False)

    def pulsar(self) -> bool:
        """Pulsación del interruptor. Devuelve si la luz cambió."""
        self._pub(self._n(casa.INTERRUPTOR), {"action": "toggle"})
        if (casa.INTERRUPTOR, casa.LUZ) not in self.enlaces:
            return False                 # sin enlace, nadie obedece
        luz = self._n(casa.LUZ)
        est = self.estados[luz]
        est["state"] = "OFF" if est["state"] == "ON" else "ON"
        self._pub(luz, est)              # el informe de la luz
        return True
