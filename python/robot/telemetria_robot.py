"""Telemetría MQTT del robot 75a (capítulo 75): leerla, resumirla y simularla.

Temas (los de src/telemetria_mqtt.cpp):
  robot/<id>/disponible   online | offline, retenido (last will)
  robot/<id>/telemetria   JSON cada 500 ms
  robot/<id>/orden        parar | manual | auto | rearmar

Uso:  python -m robot.telemetria_robot --host 192.168.1.10
      (imprime una línea por mensaje y, al cortar con Ctrl+C, el resumen)
"""
from __future__ import annotations

import argparse
import json
import math
from dataclasses import dataclass, field

from . import comportamiento as C

CAMPOS = ("t", "estado", "motivo", "x", "y", "th", "v", "w", "w_imu", "e",
          "d_obst", "d_persona", "bat_v", "bat_a", "incl", "us")


def leer(texto: str | bytes) -> dict:
    """Valida un JSON de telemetría y pasa −1 (sin dato) a None."""
    m = json.loads(texto)
    faltan = [c for c in CAMPOS if c not in m]
    if faltan:
        raise ValueError(f"faltan campos: {faltan}")
    if m["estado"] not in C.NOMBRES:
        raise ValueError(f"estado desconocido: {m['estado']}")
    for c in ("d_obst", "d_persona"):
        if m[c] < 0:
            m[c] = None
    return m


def json_de_simulacion(datos: dict, j: int) -> str:
    """El JSON que publicaría el robot en la muestra j de autonomo.simular()."""
    def num(x, dec):
        return -1 if (x is None or not math.isfinite(x)) else round(float(x), dec)
    return json.dumps({
        "t": int(datos["t"][j] * 1000), "estado": C.NOMBRES[int(datos["estado"][j])],
        "motivo": 0, "x": num(datos["x"][j], 3), "y": num(datos["y"][j], 3),
        "th": num(datos["th"][j], 3), "v": num(datos["v"][j], 3), "w": num(datos["w"][j], 3),
        "w_imu": num(datos["w"][j], 3), "e": num(datos["e"][j], 2) if math.isfinite(datos["e"][j]) else 0,
        "d_obst": num(datos["d_obst"][j], 3), "d_persona": num(datos["d_persona"][j], 2),
        "bat_v": 11.1, "bat_a": 0.5, "incl": 0.0, "us": [0, 0, 0, 0]})


@dataclass
class Resumen:
    mensajes: int = 0
    estados: dict = field(default_factory=dict)       # nombre → mensajes
    transiciones: list = field(default_factory=list)  # (t, de, a)
    deriva_giro: float = 0.0                          # máx |w − w_imu|
    peor_us: list = field(default_factory=lambda: [0, 0, 0, 0])
    _ultimo: str | None = None

    def meter(self, m: dict) -> None:
        self.mensajes += 1
        e = m["estado"]
        self.estados[e] = self.estados.get(e, 0) + 1
        if self._ultimo is not None and e != self._ultimo:
            self.transiciones.append((m["t"], self._ultimo, e))
        self._ultimo = e
        self.deriva_giro = max(self.deriva_giro, abs(m["w"] - m["w_imu"]))
        self.peor_us = [max(a, b) for a, b in zip(self.peor_us, m["us"])]


def principal(argv=None) -> None:   # pragma: no cover - necesita un broker con el robot
    import paho.mqtt.client as mqtt
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--host", default="localhost")
    ap.add_argument("--puerto", type=int, default=1883)
    ap.add_argument("--orden", choices=("parar", "manual", "auto", "rearmar"))
    a = ap.parse_args(argv)
    r = Resumen()

    def al_recibir(cli, _u, msg):
        if msg.topic.endswith("/telemetria"):
            m = leer(msg.payload)
            r.meter(m)
            print(f"{m['t']:>8} {m['estado']:<12} v {m['v']:+.2f} láser {m['d_obst']}")
        else:
            print(msg.topic, msg.payload.decode())
            if a.orden and msg.topic.endswith("/disponible"):
                cli.publish(msg.topic.replace("disponible", "orden"), a.orden, qos=1)

    cli = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
    cli.on_connect = lambda c, *_: c.subscribe("robot/+/#")
    cli.on_message = al_recibir
    cli.connect(a.host, a.puerto)
    try:
        cli.loop_forever()
    except KeyboardInterrupt:
        print(r.estados, r.transiciones[-5:], "peores µs:", r.peor_us)


if __name__ == "__main__":
    principal()
