"""Casa simulada para el panel 79a contra un broker real: luces de Zigbee2MQTT y el nodo de relés 79b.

Hace lo que harían Zigbee2MQTT y el firmware de 79b: contesta a cada orden en …/set con el estado en el tema del
aparato (JSON retenido para Z2M; «ON»/«OFF» retenido en …/estado para los relés) y publica su disponibilidad.
Un aparato de la lista `mudos` no contesta nunca, para probar el vencimiento de la orden.

    python -m panel79.casa_simulada --host 127.0.0.1 --puerto 1883
"""
from __future__ import annotations

import argparse
import json
import threading

import paho.mqtt.client as mqtt

LUCES = ["salon/lampara", "cocina/techo", "dormitorio/mesilla"]
RELES = ["casa/nodo-reles/r1", "casa/nodo-reles/r2"]


class CasaSimulada:
    def __init__(self, host: str, puerto: int, mudos: tuple[str, ...] = ()):
        self.mudos = set(mudos)
        self.estado = {n: {"state": "OFF", "brightness": 254} for n in LUCES}
        self.estado |= {r: "OFF" for r in RELES}
        self.ordenes: list[tuple[str, str]] = []
        self.listo = threading.Event()
        self.c = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id="casa-simulada")
        self.c.will_set("casa/nodo-reles/disponible", "offline", qos=1, retain=True)
        self.c.on_connect = self._conectado
        self.c.on_message = self._mensaje
        self.host, self.puerto = host, puerto

    def __enter__(self):
        self.c.connect(self.host, self.puerto)
        self.c.loop_start()
        if not self.listo.wait(5):
            raise TimeoutError("la casa simulada no conecta")
        return self

    def __exit__(self, *exc):
        self.c.disconnect()
        self.c.loop_stop()

    def _conectado(self, c, *_):
        c.subscribe([("zigbee2mqtt/+/+/set", 1), ("casa/nodo-reles/+/set", 1)])
        c.publish("casa/nodo-reles/disponible", "online", qos=1, retain=True)
        for n in LUCES:
            self._publicar_luz(n)
            c.publish(f"zigbee2mqtt/{n}/availability", json.dumps({"state": "online"}), qos=1, retain=True)
        for r in RELES:
            c.publish(f"{r}/estado", self.estado[r], qos=1, retain=True)
        self.listo.set()

    def _publicar_luz(self, n: str):
        self.c.publish(f"zigbee2mqtt/{n}", json.dumps(self.estado[n]), qos=1, retain=True)

    def _mensaje(self, c, _u, m):
        tema, carga = m.topic, m.payload.decode()
        self.ordenes.append((tema, carga))
        base = tema[: -len("/set")]
        if tema.startswith("zigbee2mqtt/"):
            n = base[len("zigbee2mqtt/"):]
            if n in self.mudos or n not in self.estado:
                return
            orden = json.loads(carga)
            self.estado[n].update({k: v for k, v in orden.items() if k in ("state", "brightness")})
            self._publicar_luz(n)
        elif base in RELES and base not in self.mudos and carga in ("ON", "OFF"):
            self.estado[base] = carga
            c.publish(f"{base}/estado", carga, qos=1, retain=True)

    def medir(self, temperatura: float, humedad: int, exterior: float, potencia: int):
        self.c.publish("zigbee2mqtt/salon/sensor",
                       json.dumps({"temperature": temperatura, "humidity": humedad, "linkquality": 120}))
        self.c.publish("casa/exterior/temperatura", f"{exterior:.1f}")
        self.c.publish("casa/energia/potencia", str(potencia))


if __name__ == "__main__":
    a = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    a.add_argument("--host", default="127.0.0.1")
    a.add_argument("--puerto", type=int, default=1883)
    args = a.parse_args()
    with CasaSimulada(args.host, args.puerto):
        print("Casa simulada en marcha; Ctrl+C para salir")
        threading.Event().wait()
