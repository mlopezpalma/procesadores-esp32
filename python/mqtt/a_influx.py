"""De MQTT a InfluxDB 2: cada medida JSON, una línea de protocolo.

Hace a mano lo que haría un flujo de Node-RED («mqtt in» → «json» →
«influxdb out»), para ver qué se guarda. El protocolo de línea es:
  medida,etiqueta=valor campo=valor marca_de_tiempo_ns

    python -m mqtt.a_influx --url http://localhost:8086 \
        --org casa --bucket libro --token $INFLUX_TOKEN
"""
from __future__ import annotations

import argparse
import json
import time
import urllib.request

import paho.mqtt.client as mqtt


def linea(tema: str, carga: bytes, t_ns: int) -> str | None:
    """libro/<id>/<medida> con JSON plano → línea; None si no vale."""
    partes = tema.split("/")
    if len(partes) != 3 or partes[0] != "libro":
        return None
    try:
        datos = json.loads(carga)
    except ValueError:
        return None
    if not isinstance(datos, dict):
        return None
    campos = []
    for k, v in sorted(datos.items()):
        if isinstance(v, bool):
            campos.append(f"{k}={str(v).lower()}")
        elif isinstance(v, int):
            campos.append(f"{k}={v}i")         # i: entero en Influx
        elif isinstance(v, float):
            campos.append(f"{k}={v}")
    if not campos:
        return None
    return f"{partes[2]},placa={partes[1]} {','.join(campos)} {t_ns}"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--broker", default="127.0.0.1")
    ap.add_argument("--url", default="http://localhost:8086")
    ap.add_argument("--org", required=True)
    ap.add_argument("--bucket", required=True)
    ap.add_argument("--token", required=True)
    a = ap.parse_args()
    destino = (f"{a.url}/api/v2/write?org={a.org}&bucket={a.bucket}"
               "&precision=ns")

    def al_recibir(cli, datos, msg):
        ln = linea(msg.topic, msg.payload, time.time_ns())
        if ln is None:
            return
        pet = urllib.request.Request(destino, data=ln.encode(),
                                     method="POST", headers={
                                         "Authorization":
                                             f"Token {a.token}"})
        urllib.request.urlopen(pet, timeout=5)
        print(ln)

    c = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
    c.on_connect = lambda cli, d, f, rc, p: cli.subscribe("libro/+/+")
    c.on_message = al_recibir
    c.connect(a.broker)
    c.loop_forever()


if __name__ == "__main__":
    main()
