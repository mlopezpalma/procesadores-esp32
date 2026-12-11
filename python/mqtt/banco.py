"""Banco MQTT: latencia y caudal según el QoS con un Mosquitto local.

Mide el lado del PC: publicador y suscriptor son dos clientes
paho-mqtt en el mismo proceso, conectados por el bucle local
(127.0.0.1) a un Mosquitto arrancado para la ocasión. No hay radio,
ni WiFi, ni ESP32: el resultado es el suelo de lo que añade el
protocolo y el broker, no la latencia de una placa.

- Latencia: un mensaje cada vez; se espera a recibirlo antes de
  enviar el siguiente. Se guarda el tiempo de ida (publicar → llegar
  al suscriptor) con time.perf_counter, el mismo reloj en los dos
  extremos porque están en el mismo proceso.
- Caudal: se publican M mensajes seguidos y se mide cuánto tarda en
  llegar el último. paho deja como mucho 20 mensajes QoS > 0 en
  vuelo (max_inflight_messages) y Mosquitto otros 20 por cliente.

    python -m mqtt.banco         # escribe banco-resultados.json
    python -m mqtt.banco --rapido --salida /tmp/b.json
"""
from __future__ import annotations

import argparse
import json
import os
import platform
import statistics
import struct
import threading
import time
from datetime import datetime, timezone
from pathlib import Path

import paho.mqtt.client as mqtt

from .broker_local import BrokerLocal

AQUI = Path(__file__).resolve().parent
SALIDA = AQUI / "banco-resultados.json"


class Par:
    """Publicador y suscriptor conectados al mismo broker."""

    def __init__(self, puerto: int, qos: int, tema: str):
        self.qos, self.tema = qos, tema
        self.recibidos = 0
        self.ultimo = threading.Event()
        self.llegada = threading.Event()
        self.esperados = 0
        self.t_llegada = 0.0
        self.sub = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2,
                               client_id=f"banco-sub-{qos}")
        self.pub = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2,
                               client_id=f"banco-pub-{qos}")
        self.sub.on_message = self._mensaje
        listo = threading.Event()
        self.sub.on_subscribe = lambda *a: listo.set()
        for c in (self.sub, self.pub):
            c.connect("127.0.0.1", puerto, keepalive=60)
            c.loop_start()
        self.sub.subscribe(tema, qos)
        if not listo.wait(5):
            raise TimeoutError("sin SUBACK")

    def _mensaje(self, cli, datos, msg):
        self.t_llegada = time.perf_counter()
        self.recibidos += 1
        self.llegada.set()
        if self.recibidos >= self.esperados:
            self.ultimo.set()

    def latencias(self, n: int, carga: int) -> list[float]:
        """n mensajes de uno en uno; devuelve los tiempos en µs."""
        relleno = bytes(max(0, carga - 8))
        tiempos = []
        self.esperados = 10 ** 9
        for i in range(n):
            self.llegada.clear()
            t0 = time.perf_counter()
            self.pub.publish(self.tema, struct.pack(">d", t0) + relleno,
                             qos=self.qos)
            if not self.llegada.wait(2):
                continue                         # perdido: no cuenta
            tiempos.append((self.t_llegada - t0) * 1e6)
        return tiempos

    def caudal(self, m: int, carga: int) -> tuple[float, int]:
        """m mensajes seguidos; devuelve (segundos, recibidos)."""
        datos = bytes(carga)
        self.recibidos = 0
        self.esperados = m
        self.ultimo.clear()
        t0 = time.perf_counter()
        for _ in range(m):
            info = self.pub.publish(self.tema, datos, qos=self.qos)
            if info.rc == mqtt.MQTT_ERR_QUEUE_SIZE:
                time.sleep(0.001)
        self.ultimo.wait(30)
        return self.t_llegada - t0, self.recibidos

    def cerrar(self) -> None:
        for c in (self.pub, self.sub):
            c.disconnect()
            c.loop_stop()


def percentil(xs: list[float], p: float) -> float:
    xs = sorted(xs)
    k = (len(xs) - 1) * p / 100
    i = int(k)
    j = min(i + 1, len(xs) - 1)
    return xs[i] + (xs[j] - xs[i]) * (k - i)


def medir(n_lat: int = 1000, m_caudal: int = 5000,
          carga: int = 64) -> dict:
    res = {"fecha": datetime.now(timezone.utc).isoformat(
               timespec="seconds"),
           "maquina": f"{platform.system()} {platform.machine()}",
           "python": platform.python_version(),
           "paho": mqtt.__version__ if hasattr(mqtt, "__version__")
           else "2.x",
           "n_latencia": n_lat, "m_caudal": m_caudal,
           "carga_bytes": carga, "qos": {},
           "carga_sistema": round(os.getloadavg()[0], 1)
           if hasattr(os, "getloadavg") else None}
    with BrokerLocal() as b:
        res["mosquitto"] = b.version()
        for qos in (0, 1, 2):
            par = Par(b.puerto, qos, f"banco/q{qos}")
            par.latencias(min(50, n_lat), carga)      # calentamiento
            lat = par.latencias(n_lat, carga)
            seg, recibidos = par.caudal(m_caudal, carga)
            par.cerrar()
            res["qos"][str(qos)] = {
                "lat_mediana_us": statistics.median(lat),
                "lat_p95_us": percentil(lat, 95),
                "lat_p99_us": percentil(lat, 99),
                "lat_min_us": min(lat),
                "lat_perdidos": n_lat - len(lat),
                "caudal_msg_s": recibidos / seg if seg > 0 else 0.0,
                "caudal_recibidos": recibidos,
                "caudal_segundos": seg,
                "histograma_us": [round(x, 1) for x in lat],
            }
    return res


def main() -> None:
    ap = argparse.ArgumentParser(description="Banco MQTT por QoS")
    ap.add_argument("--rapido", action="store_true",
                    help="200 mensajes de latencia y 1000 de caudal")
    ap.add_argument("--carga", type=int, default=64)
    ap.add_argument("--salida", type=Path, default=SALIDA)
    a = ap.parse_args()
    n, m = (200, 1000) if a.rapido else (1000, 5000)
    r = medir(n, m, a.carga)
    a.salida.write_text(json.dumps(r, indent=1), encoding="utf-8")
    for q, d in r["qos"].items():
        print(f"QoS {q}: mediana {d['lat_mediana_us']:.0f} µs, "
              f"p99 {d['lat_p99_us']:.0f} µs, "
              f"caudal {d['caudal_msg_s']:.0f} mensajes/s")


if __name__ == "__main__":
    main()
