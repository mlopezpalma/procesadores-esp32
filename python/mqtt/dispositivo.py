"""«ESP32 simulado» con paho-mqtt 2.x: sensor, relé, retain y last will.

Usa los mismos temas que los proyectos 42a y 42b, así que sirve
para probar el panel, Home Assistant o el banco sin una placa:

  libro/<id>/estado        "online" (retain) / "offline" (last will)
  libro/<id>/temperatura   {"temp": 21.5, "n": 7}   QoS 0
  libro/<id>/rele/set      "ON" | "OFF"              órdenes, QoS 1
  libro/<id>/rele          "ON" | "OFF"              estado, retain

Si la orden llega por MQTT 5 con «response topic», contesta también
allí con los mismos «correlation data» (petición y respuesta).

    python -m mqtt.dispositivo --id sim1 --broker 127.0.0.1
"""
from __future__ import annotations

import argparse
import json
import math
import random
import threading
import time

import paho.mqtt.client as mqtt
from paho.mqtt.properties import Properties
from paho.mqtt.packettypes import PacketTypes


class Dispositivo:
    def __init__(self, ident: str, host: str = "127.0.0.1",
                 puerto: int = 1883, v5: bool = True,
                 usuario: str | None = None, clave: str | None = None):
        self.base = f"libro/{ident}"
        self.rele = "OFF"
        self.n = 0
        proto = mqtt.MQTTv5 if v5 else mqtt.MQTTv311
        # paho 2.x: la versión de la API de callbacks es obligatoria
        self.c = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2,
                             client_id=f"sim-{ident}", protocol=proto)
        if usuario:
            self.c.username_pw_set(usuario, clave)
        self.c.will_set(f"{self.base}/estado", "offline", qos=1,
                        retain=True)
        self.c.on_connect = self._conectado
        self.c.on_message = self._mensaje
        self.conectado = threading.Event()
        self.c.connect(host, puerto, keepalive=15)

    def _conectado(self, cliente, datos, banderas, codigo, props):
        if codigo.is_failure:
            print("Conexión rechazada:", codigo)
            return
        cliente.publish(f"{self.base}/estado", "online", qos=1,
                        retain=True)
        cliente.publish(f"{self.base}/rele", self.rele, qos=1,
                        retain=True)
        cliente.subscribe(f"{self.base}/rele/set", qos=1)
        self.conectado.set()

    def _mensaje(self, cliente, datos, msg):
        orden = msg.payload.decode(errors="replace").strip().upper()
        if orden not in ("ON", "OFF"):
            return                        # se ignora lo que no entiende
        self.rele = orden
        cliente.publish(f"{self.base}/rele", orden, qos=1, retain=True)
        p = getattr(msg, "properties", None)
        if p is not None and hasattr(p, "ResponseTopic"):
            r = Properties(PacketTypes.PUBLISH)
            if hasattr(p, "CorrelationData"):
                r.CorrelationData = p.CorrelationData
            cliente.publish(p.ResponseTopic, orden, qos=1,
                            properties=r)

    def medir(self) -> dict:
        """Temperatura sintética: 21 °C ± 2 °C de ciclo y ruido."""
        self.n += 1
        t = 21 + 2 * math.sin(self.n / 20) + random.gauss(0, 0.1)
        return {"temp": round(t, 2), "n": self.n}

    def publicar(self) -> None:
        self.c.publish(f"{self.base}/temperatura",
                       json.dumps(self.medir()), qos=0)

    def arrancar(self) -> None:
        self.c.loop_start()

    def parar(self, limpio: bool = True) -> None:
        """Con limpio=False corta el socket sin DISCONNECT."""
        if limpio:
            self.c.publish(f"{self.base}/estado", "offline", qos=1,
                           retain=True).wait_for_publish(2)
            self.c.disconnect()
        else:
            self.c.socket().close()
        self.c.loop_stop()


def main() -> None:
    ap = argparse.ArgumentParser(description="ESP32 simulado")
    ap.add_argument("--id", default="sim1")
    ap.add_argument("--broker", default="127.0.0.1")
    ap.add_argument("--puerto", type=int, default=1883)
    ap.add_argument("--periodo", type=float, default=5.0)
    a = ap.parse_args()
    d = Dispositivo(a.id, a.broker, a.puerto)
    d.arrancar()
    try:
        while True:
            d.publicar()
            time.sleep(a.periodo)
    except KeyboardInterrupt:
        d.parar()


if __name__ == "__main__":
    main()
