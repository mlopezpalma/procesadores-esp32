"""Capítulo 48, ejercicio 10 — Automatización en Python con Zigbee2MQTT.

Enciende la luz del salón cuando el sensor del jardín baja de 18 °C y la
apaga cuando sube de 18,5 °C (histéresis). Solo envía una orden cuando
la decisión cambia, para no inundar la red Zigbee.

Uso:  python -m zigbee.automatizacion --host 192.168.1.10
"""
from __future__ import annotations

from .z2m import Zigbee2MQTT

UMBRAL = 18.0         # °C: por debajo, luz encendida
HISTERESIS = 0.5      # °C: se apaga por encima de UMBRAL + HISTERESIS


def decidir(temp: float, encendida: bool) -> bool:
    """Nuevo estado de la luz con histéresis."""
    if temp < UMBRAL:
        return True
    if temp > UMBRAL + HISTERESIS:
        return False
    return encendida


class Automatismo:
    def __init__(self, z: Zigbee2MQTT, sensor: str, luz: str):
        self.z, self.luz, self.encendida = z, luz, None
        z.al_cambiar(sensor, self._al_medir)

    def _al_medir(self, estado: dict) -> None:
        temp = estado.get("temperature")
        if temp is None:
            return
        nuevo = decidir(temp, bool(self.encendida))
        if nuevo != self.encendida:
            self.encendida = nuevo
            self.z.poner(self.luz, state="ON" if nuevo else "OFF")


if __name__ == "__main__":
    import argparse
    import time
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--host", default="127.0.0.1")
    ap.add_argument("--sensor", default="jardin/sensor")
    ap.add_argument("--luz", default="salon/bombilla")
    a = ap.parse_args()
    Automatismo(Zigbee2MQTT(a.host), a.sensor, a.luz)
    while True:
        time.sleep(1)
