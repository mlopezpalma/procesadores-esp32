"""Enviar una orden y esperar la respuesta (petición y respuesta, v5).

La orden lleva dos propiedades de MQTT 5: «response topic», el tema
donde quieres la respuesta, y «correlation data», un identificador
que el dispositivo devuelve tal cual para que sepas a qué orden
contesta. Con MQTT 3.1.1 tendrías que inventar ese protocolo tú.

    python -m mqtt.orden libro/sim1/rele/set ON
"""
from __future__ import annotations

import argparse
import queue
import uuid

import paho.mqtt.client as mqtt
from paho.mqtt.packettypes import PacketTypes
from paho.mqtt.properties import Properties


def pedir(tema: str, orden: str, host: str = "127.0.0.1",
          puerto: int = 1883, espera: float = 3.0) -> str | None:
    """Publica la orden y devuelve la respuesta, o None si no llega."""
    ident = uuid.uuid4().hex[:8]
    respuesta = f"libro/respuestas/{ident}"
    correlacion = uuid.uuid4().bytes
    cola: queue.Queue = queue.Queue()

    def al_conectar(cli, datos, banderas, codigo, props):
        cli.subscribe(respuesta, qos=1)

    def al_suscribir(cli, datos, mid, codigos, props):
        p = Properties(PacketTypes.PUBLISH)
        p.ResponseTopic = respuesta
        p.CorrelationData = correlacion
        p.MessageExpiryInterval = int(espera)   # caduca si nadie la lee
        cli.publish(tema, orden, qos=1, properties=p)

    def al_recibir(cli, datos, msg):
        corr = getattr(msg.properties, "CorrelationData", b"")
        if corr == correlacion:
            cola.put(msg.payload.decode())

    c = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2,
                    client_id=f"orden-{ident}", protocol=mqtt.MQTTv5)
    c.on_connect, c.on_subscribe = al_conectar, al_suscribir
    c.on_message = al_recibir
    c.connect(host, puerto)
    c.loop_start()
    try:
        return cola.get(timeout=espera)
    except queue.Empty:
        return None
    finally:
        c.disconnect()
        c.loop_stop()


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("tema")
    ap.add_argument("orden")
    ap.add_argument("--broker", default="127.0.0.1")
    ap.add_argument("--puerto", type=int, default=1883)
    a = ap.parse_args()
    r = pedir(a.tema, a.orden, a.broker, a.puerto)
    print(r if r is not None else "Sin respuesta (¿dispositivo caído?)")


if __name__ == "__main__":
    main()
