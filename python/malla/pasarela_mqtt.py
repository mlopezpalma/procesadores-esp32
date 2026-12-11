"""Pasarela del MQTT de Meshtastic (protobuf cifrado) a JSON y a HA.

Un nodo con el módulo MQTT publica cada paquete que oye como un
ServiceEnvelope en <raíz>/2/e/<canal>/<!nodo> (MQTT.h del firmware:
cryptTopic = "/2/e/"; la raíz por defecto es "msh"). Este programa:
1. se suscribe a <raíz>/2/e/#;
2. descifra cada sobre con la clave de su canal (malla.protocolo);
3. publica el resultado en JSON en malla/<!nodo>/<puerto>;
4. la primera vez que ve telemetría ambiental de un nodo, publica el
   descubrimiento de Home Assistant (temperatura y humedad), retenido.

Uso: python -m malla.pasarela_mqtt --raiz msh/EU_868 \\
         --canal LongFast:AQ==
"""
from __future__ import annotations

import argparse
import base64
import json

from . import protocolo as P


def config_ha(nodo: str) -> tuple[str, dict]:
    """Descubrimiento «por dispositivo» de un nodo con sensor."""
    uid = "malla_" + nodo.lstrip("!")
    comun = {"platform": "sensor",
             "state_topic": f"malla/{nodo}/TELEMETRY_APP"}
    temp = dict(comun, unique_id=uid + "_temp", name="Temperatura",
                device_class="temperature", unit_of_measurement="°C",
                value_template="{{ value_json.temperatura_c }}")
    hum = dict(comun, unique_id=uid + "_hum", name="Humedad",
               device_class="humidity", unit_of_measurement="%",
               value_template="{{ value_json.humedad_pct }}")
    return f"homeassistant/device/{uid}/config", {
        "device": {"identifiers": [uid], "manufacturer": "Meshtastic",
                   "name": f"Nodo Meshtastic {nodo}"},
        "origin": {"name": "libro-esp32-malla"},
        "components": {"temp": temp, "hum": hum}}


class Pasarela:
    """Sin red: recibe (tema, bytes) y da [(tema, carga, retenido)]."""

    def __init__(self, claves: dict[str, bytes]):
        self.claves = claves
        self.anunciados: set[str] = set()

    def procesar(self, tema: str, datos: bytes) -> list:
        try:
            m = P.leer_sobre_mqtt(datos, self.claves)
        except Exception:   # noqa: BLE001 - no era un ServiceEnvelope
            return []
        if "puerto" not in m:              # cifrado sin clave
            return []
        salida, nodo = [], m["de"]
        if "temperatura_c" in m and nodo not in self.anunciados:
            t, c = config_ha(nodo)
            salida.append((t, json.dumps(c), True))
            self.anunciados.add(nodo)
        texto = json.dumps(m, ensure_ascii=False)
        salida.append((f"malla/{nodo}/{m['puerto']}", texto, False))
        return salida


def leer_canal(texto: str) -> tuple[str, bytes]:
    """«LongFast:AQ==» → ("LongFast", clave). La PSK va en base64."""
    nombre, psk = texto.split(":", 1)
    return nombre, P.expandir_psk(base64.b64decode(psk))


def principal() -> None:   # pragma: no cover - se prueba Pasarela
    import paho.mqtt.client as mqtt

    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--host", default="127.0.0.1")
    ap.add_argument("--puerto", type=int, default=1883)
    ap.add_argument("--raiz", default="msh")
    ap.add_argument("--canal", action="append",
                    default=["LongFast:AQ=="])
    a = ap.parse_args()
    pas = Pasarela(dict(leer_canal(c) for c in a.canal))
    cli = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
    cli.on_connect = lambda c, *_: c.subscribe(f"{a.raiz}/2/e/#")

    def al_recibir(c, _u, msg):
        for tema, carga, ret in pas.procesar(msg.topic, msg.payload):
            c.publish(tema, carga, qos=0, retain=ret)
            print(tema, carga)

    cli.on_message = al_recibir
    cli.connect(a.host, a.puerto)
    cli.loop_forever()


if __name__ == "__main__":
    principal()
