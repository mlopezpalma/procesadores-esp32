"""Aviso de helada por la malla (capítulo 52, ejercicio 14).

Escucha la telemetría ambiental de todos los nodos y, si la temperatura
de alguno baja del límite, envía un aviso al canal elegido, como mucho
uno cada 30 minutos por nodo para no ocupar el canal compartido.
La decisión está en una clase sin radio, que se prueba con pytest.

Uso: python -m malla.aviso --serie /dev/ttyUSB0 --limite 2 --canal 1
"""
from __future__ import annotations

import argparse
import time


class Avisador:
    def __init__(self, limite_c=2.0, intervalo_s=1800.0):
        self.limite_c = limite_c
        self.intervalo_s = intervalo_s
        self.ultimo: dict[str, float] = {}     # nodo → último aviso

    def decidir(self, paquete: dict, ahora: float) -> str | None:
        """Texto del aviso, o None si no toca avisar."""
        d = paquete.get("decoded", {})
        if d.get("portnum") != "TELEMETRY_APP":
            return None
        medidas = d.get("telemetry", {}).get("environmentMetrics", {})
        t = medidas.get("temperature")
        if t is None or t >= self.limite_c:
            return None
        nodo = paquete.get("fromId") or f"!{paquete.get('from', 0):08x}"
        if ahora - self.ultimo.get(nodo, -1e12) < self.intervalo_s:
            return None                     # ya avisó hace poco
        self.ultimo[nodo] = ahora
        return f"Helada en {nodo}: {t:.1f} °C"


def principal() -> None:   # pragma: no cover - necesita un nodo real
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--serie", help="puerto serie (sin él, lo busca)")
    ap.add_argument("--limite", type=float, default=2.0)
    ap.add_argument("--canal", type=int, default=1)
    a = ap.parse_args()
    from meshtastic.serial_interface import SerialInterface
    from pubsub import pub

    nodo = SerialInterface(devPath=a.serie)
    avisador = Avisador(a.limite)

    def al_recibir(packet, interface):
        texto = avisador.decidir(packet, time.monotonic())
        if texto:
            print(texto)
            interface.sendText(texto, channelIndex=a.canal)

    pub.subscribe(al_recibir, "meshtastic.receive")
    try:
        while True:
            time.sleep(1)
    finally:
        nodo.close()


if __name__ == "__main__":
    principal()
