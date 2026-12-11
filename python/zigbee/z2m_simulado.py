"""Puente que imita a Zigbee2MQTT para probar sin radio ni coordinador (capítulo 48).

Publica `bridge/state` y `bridge/devices` retenidos, contesta a
`bridge/request/permit_join` con la misma transacción, y para cada
dispositivo simulado responde a `<nombre>/set` y `<nombre>/get` como lo
haría Z2M: aplica el cambio y publica el estado completo en `<nombre>`.
No habla Zigbee: es un doble de pruebas del lado MQTT.
"""
from __future__ import annotations

import json
import re
import threading

import paho.mqtt.client as mqtt

from .codigo_instalacion import comprobar

DISPOSITIVOS = [
    {"friendly_name": "Coordinator", "ieee_address": "0x00124b0000000001", "type": "Coordinator"},
    {"friendly_name": "salon/bombilla", "ieee_address": "0x404ccafffe000047", "type": "EndDevice",
     "definition": {"model": "47b", "vendor": "Libro ESP32"}},
    {"friendly_name": "jardin/sensor", "ieee_address": "0x404ccafffe00047a", "type": "EndDevice",
     "definition": {"model": "47a", "vendor": "Libro ESP32"}},
    {"friendly_name": "cocina/contador", "ieee_address": "0x404ccafffe00047f", "type": "Router",
     "definition": {"model": "LibroContador", "vendor": "Libro ESP32"}},
]


class PuenteSimulado:
    def __init__(self, puerto: int, base: str = "zigbee2mqtt"):
        self.base = base
        self.union = 0
        self.estados = {
            "salon/bombilla": {"state": "OFF", "brightness": 254, "linkquality": 120},
            "jardin/sensor": {"temperature": 21.5, "humidity": 48.0, "battery": 100},
            "cocina/contador": {"pulsos": 0, "periodo": 60},
        }
        self.c = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
        self.c.will_set(f"{base}/bridge/state", json.dumps({"state": "offline"}), 1, True)
        self.c.on_message = self._mensaje
        listo = threading.Event()
        self.c.on_subscribe = lambda *a: listo.set()
        self.c.connect("127.0.0.1", puerto)
        self.c.loop_start()
        self.c.subscribe([(f"{base}/+/set", 1), (f"{base}/+/get", 1),
                          (f"{base}/+/+/set", 1), (f"{base}/+/+/get", 1),
                          (f"{base}/bridge/request/#", 1)])
        listo.wait(5)
        self._pub("bridge/state", {"state": "online"}, retener=True)
        self._pub("bridge/devices", DISPOSITIVOS, retener=True)

    def _pub(self, tema, datos, retener=False, esperar=True):
        """Publica en JSON. Dentro de un callback no se espera la confirmación:
        el hilo que la recibiría es el mismo que está ejecutando el callback."""
        info = self.c.publish(f"{self.base}/{tema}", json.dumps(datos), qos=1, retain=retener)
        if esperar:
            info.wait_for_publish(5)

    def _mensaje(self, cliente, datos, m):
        tema = m.topic[len(self.base) + 1:]
        try:
            carga = json.loads(m.payload)
        except ValueError:
            return
        if tema.startswith("bridge/request/"):
            orden = tema.split("/", 2)[2]
            resp = {"data": {}, "status": "error", "error": f"orden no simulada: {orden}"}
            if orden == "permit_join":
                if isinstance(carga.get("time"), int) and 0 <= carga["time"] <= 254:
                    self.union = carga["time"]
                    resp = {"data": {"time": self.union}, "status": "ok"}
                else:
                    resp = {"data": {}, "status": "error", "error": "Invalid payload"}
            elif orden == "install_code/add":
                # Comprueba el CRC de un código de 16 bytes + 2 de CRC escrito en hexadecimal
                m = re.search(r"[0-9A-Fa-f]{36}$", str(carga.get("value", "")))
                try:
                    comprobar(bytes.fromhex(m.group(0)))
                    resp = {"data": {"value": carga["value"]}, "status": "ok"}
                except (AttributeError, ValueError):
                    resp = {"data": {}, "status": "error", "error": "Invalid install code"}
            elif orden == "device/ota_update/update":
                nombre = carga.get("id")
                if nombre in self.estados:
                    resp = {"data": {"id": nombre, "from": {"file_version": 0x01010100},
                                     "to": {"file_version": 0x01010101}}, "status": "ok"}
                else:
                    resp = {"data": {}, "status": "error", "error": f"Device '{nombre}' does not exist"}
            if "transaction" in carga:
                resp["transaction"] = carga["transaction"]
            self._pub(f"bridge/response/{orden}", resp, esperar=False)
            return
        nombre, accion = tema.rsplit("/", 1)
        if nombre not in self.estados:
            return
        if accion == "set":
            est = self.estados[nombre]
            for k, v in carga.items():
                if k == "state" and v == "TOGGLE":
                    v = "OFF" if est.get("state") == "ON" else "ON"
                est[k] = v
        self._pub(nombre, self.estados[nombre], esperar=False)

    def informar(self, nombre: str, **campos) -> None:
        """Simula un informe del dispositivo (p. ej. una temperatura nueva)."""
        self.estados[nombre].update(campos)
        self._pub(nombre, self.estados[nombre])

    def cerrar(self) -> None:
        self._pub("bridge/state", {"state": "offline"}, retener=True)
        self.c.loop_stop()
        self.c.disconnect()
