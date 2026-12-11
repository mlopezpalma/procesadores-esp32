"""Una estación 73a simulada: publica lo mismo que la placa.

Sirve para montar InfluxDB, Grafana y Home Assistant antes de tener
la placa, y para las pruebas. Cada «despertar» publica la carga de
estacion.carga en libro/<placa>/meteo (retenida, QoS 1) y, en el
primero, el descubrimiento de Home Assistant.

    python -m estacion.simulada --host 192.168.1.10 --cada 5
"""
from __future__ import annotations

import json
import math
import random

import paho.mqtt.client as mqtt

from . import descubrimiento


def lectura(n: int, semilla: int = 0) -> dict:
    """Un día de 288 despertares: temperatura y luz con forma de
    día, CO₂ que sube por la noche (habitación cerrada) y batería
    que baja muy despacio. Valores verosímiles, no medidos."""
    r = random.Random(semilla * 100003 + n)
    h = (n % 288) / 12                      # hora del día
    sol = max(0.0, math.sin(math.pi * (h - 7) / 13))
    return {"t": round(16 + 8 * sol + r.gauss(0, 0.1), 2),
            "hr": round(70 - 25 * sol + r.gauss(0, 0.5), 1),
            "p": round(1013 + 2 * math.sin(n / 500), 1),
            "co2": int(450 + 500 * (1 - sol) * (h > 20 or h < 8)),
            "lux": round(20000 * sol, 1),
            "vbat": round(4.15 - n * 2e-5, 3),
            "rssi": -60 - r.randint(0, 6), "n": n, "ms": 800}


class EstacionSimulada:
    def __init__(self, host: str, puerto: int = 1883,
                 placa: str = "5im001", periodo_s: int = 300):
        self.placa, self.periodo_s, self.n = placa, periodo_s, 0
        self.c = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2,
                             client_id=f"meteo-{placa}")
        self.c.connect(host, puerto)
        self.c.loop_start()

    def despertar(self, datos: dict | None = None) -> dict:
        self.n += 1
        if self.n == 1:
            d = descubrimiento.carga(self.placa, self.periodo_s)
            self.c.publish(descubrimiento.tema_config(self.placa),
                           json.dumps(d, ensure_ascii=False), 1,
                           True).wait_for_publish(5)
        datos = datos or lectura(self.n)
        self.c.publish(f"libro/{self.placa}/meteo", json.dumps(datos),
                       1, True).wait_for_publish(5)
        return datos

    def cerrar(self) -> None:
        self.c.loop_stop()
        self.c.disconnect()


if __name__ == "__main__":
    import argparse
    import time
    ap = argparse.ArgumentParser(description="Estación 73a simulada")
    ap.add_argument("--host", default="127.0.0.1")
    ap.add_argument("--puerto", type=int, default=1883)
    ap.add_argument("--cada", type=float, default=5.0,
                    help="segundos entre despertares (la placa: 300)")
    a = ap.parse_args()
    e = EstacionSimulada(a.host, a.puerto)
    while True:
        print(e.despertar())
        time.sleep(a.cada)
