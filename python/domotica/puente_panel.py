"""Puente entre Zigbee2MQTT y la aplicación de escritorio (cap. 58).

La aplicación «Panel ESP32» habla los temas de esp32pc (capítulo 57):
  esp32pc/<id>/medida     {"t_ms": …, "temp": …, "led": …}
  esp32pc/<id>/orden      «led 1»  →  esp32pc/<id>/respuesta «ok led 1»
  esp32pc/<id>/estado     online/offline, retenido
Este puente hace que cada habitación parezca una placa: la
temperatura es la del sensor y el «led», la luz. Así la aplicación
del capítulo 58 sirve sin cambiar una línea:
  python -m domotica.puente_panel --host 192.168.1.10
  python apps/panel/panel_qt.py   →   mqtt://192.168.1.10/dormitorio
"""
from __future__ import annotations

import json
import threading
import time

import paho.mqtt.client as mqtt

from esp32pc.mensajes import Orden

from . import casa

RAIZ = "esp32pc"


class PuentePanel:
    def __init__(self, host: str, puerto: int = 1883,
                 habitaciones: dict[str, tuple[str, str]] | None = None,
                 base: str = casa.BASE, plazo: float = 3.0):
        self.hab = habitaciones or {
            "dormitorio": (casa.SENSOR, casa.LUZ)}
        self.base, self.plazo, self.t0 = base, plazo, time.monotonic()
        self.temp: dict[str, float] = {}
        self.luz: dict[str, bool] = {}
        self._cambio = threading.Condition()
        self.c = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2,
                             client_id="puente-panel")
        for h in self.hab:
            self.c.will_set(f"{RAIZ}/{h}/estado", "offline", 1, True)
        self.c.on_connect = self._conectado
        self.c.on_message = self._mensaje
        self.c.connect(host, puerto)
        self.c.loop_start()

    def _conectado(self, cli, datos, banderas, codigo, props) -> None:
        for h, (sensor, luz) in self.hab.items():
            cli.subscribe([(f"{self.base}/{sensor}", 1),
                           (f"{self.base}/{luz}", 1),
                           (f"{RAIZ}/{h}/orden", 1)])
            cli.publish(f"{RAIZ}/{h}/estado", "online", 1, True)

    def _mensaje(self, cli, datos, m) -> None:
        for h, (sensor, luz) in self.hab.items():
            if m.topic == f"{RAIZ}/{h}/orden":
                texto = m.payload.decode(errors="replace")
                threading.Thread(target=self._orden, args=(h, texto),
                                 daemon=True).start()   # puede esperar
                return
            try:
                c = json.loads(m.payload)
            except ValueError:
                return
            if m.topic == f"{self.base}/{sensor}" and \
                    "temperature" in c:
                self.temp[h] = float(c["temperature"])
                self._medida(h)
            elif m.topic == f"{self.base}/{luz}" and "state" in c:
                with self._cambio:
                    self.luz[h] = c["state"] == "ON"
                    self._cambio.notify_all()
                self._medida(h)

    def _medida(self, h: str) -> None:
        if h not in self.temp:
            return                       # sin temperatura no hay medida
        m = {"t_ms": int((time.monotonic() - self.t0) * 1000),
             "temp": self.temp[h], "led": self.luz.get(h, False),
             "id": h}
        self.c.publish(f"{RAIZ}/{h}/medida", json.dumps(m), qos=0)

    def _orden(self, h: str, texto: str) -> None:
        try:
            o = Orden.de_texto(texto)
        except ValueError as e:
            return self._responder(h, f"error {e}")
        if o.codigo != "led":
            return self._responder(h, f"error {o.codigo}: no en Zigbee")
        quiere = bool(o.valor)
        luz = self.hab[h][1]
        self.c.publish(f"{self.base}/{luz}/set", json.dumps(
            {"state": "ON" if quiere else "OFF"}), qos=1)
        with self._cambio:               # la luz confirma con su estado
            ok = self._cambio.wait_for(
                lambda: self.luz.get(h) == quiere, self.plazo)
        self._responder(h, f"ok {o.texto()}" if ok else
                        f"error {o.texto()}: la luz no contesta")

    def _responder(self, h: str, texto: str) -> None:
        self.c.publish(f"{RAIZ}/{h}/respuesta", texto, qos=1)

    def cerrar(self) -> None:
        for h in self.hab:
            self.c.publish(f"{RAIZ}/{h}/estado", "offline", 1,
                           True).wait_for_publish(2)
        self.c.loop_stop()
        self.c.disconnect()


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--host", default="127.0.0.1")
    ap.add_argument("--puerto", type=int, default=1883)
    a = ap.parse_args()
    PuentePanel(a.host, a.puerto)
    while True:
        time.sleep(60)
