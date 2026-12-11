"""Servidor del rastreador (capítulo 78): de tres fuentes a un solo formato.

Escucha en MQTT las posiciones que llegan por tres caminos y las publica
normalizadas, con la geovalla aplicada también en el servidor:

  entrada                                   de dónde viene
  v3/<app>@ttn/devices/<dev>/up             The Things Stack (LoRaWAN, capítulo 51)
  libro/lora/<pasarela>/rx                  pasarela de un canal 51e (LoRa punto a punto)
  malla/<!nodo>/POSITION_APP                pasarela de Meshtastic (capítulo 52)

  salida
  rastreador/<dev>/posicion   JSON retenido: la última posición de cada nodo
  rastreador/<dev>/alarma     JSON, QoS 1: salida o entrada de la geovalla

La clase Servidor no toca la red: procesar(tema, bytes) devuelve la lista de
(tema, carga, retenido) que hay que publicar. Así se prueba sin broker.

Uso:  python -m rastreador.servidor --host localhost --valla 41.3870,2.1700,300
"""
from __future__ import annotations

import argparse
import base64
import json
import time
from dataclasses import dataclass, field

from . import carga
from .geovalla import Circulo, Poligono

LARGO_P2P = 2 + carga.LARGO       # identificador de 16 bits + carga útil


def trama_p2p(ident: int, carga_util: bytes) -> bytes:
    """Trama LoRa punto a punto del 78a: id de 16 bits (big endian) + 11 bytes."""
    return ident.to_bytes(2, "big") + carga_util


@dataclass
class Servidor:
    valla: Circulo | None = None
    poligono: list | None = None             # [(lat, lon), …] opcional
    _vallas: dict = field(default_factory=dict)
    recibidas: int = 0

    def _valla_de(self, dev: str):
        if dev not in self._vallas:
            v = []
            if self.valla:
                v.append(Circulo(self.valla.lat, self.valla.lon, self.valla.radio, self.valla.histeresis))
            if self.poligono:
                v.append(Poligono(list(self.poligono)))
            self._vallas[dev] = v
        return self._vallas[dev]

    def leer(self, tema: str, datos: bytes) -> tuple[str, dict] | None:
        """(dispositivo, posición) o None si el mensaje no es una posición válida."""
        partes = tema.split("/")
        try:
            m = json.loads(datos)
        except (ValueError, UnicodeDecodeError):
            return None
        if partes[0] == "v3" and partes[-1] == "up":          # TTN
            up = m.get("uplink_message", {})
            crudo = base64.b64decode(up.get("frm_payload", ""))
            if len(crudo) != carga.LARGO:
                return None
            p = carga.decodificar(crudo)
            rx = up.get("rx_metadata") or [{}]
            p.update(fuente="ttn", rssi=max((r.get("rssi", -999) for r in rx), default=None),
                     sf=up.get("settings", {}).get("data_rate", {}).get("lora", {}).get("spreading_factor"))
            return m["end_device_ids"]["device_id"], p
        if partes[:2] == ["libro", "lora"] and partes[-1] == "rx":   # pasarela 51e
            b = m.get("texto", "").encode("latin-1")
            if len(b) != LARGO_P2P:
                return None
            p = carga.decodificar(b[2:])
            p.update(fuente="p2p", rssi=m.get("rssi"), sf=m.get("sf"))
            return f"p2p-{int.from_bytes(b[:2], 'big'):04x}", p
        if partes[0] == "malla" and partes[-1] == "POSITION_APP":   # Meshtastic
            if "lat" not in m:
                return None
            p = {"lat": m["lat"], "lon": m["lon"], "alt_m": m.get("alt_m", 0), "vel_kmh": None,
                 "bateria_v": None, "fijo": True, "fuera": False, "movimiento": False,
                 "alarma": False, "sats": m.get("sats", 0), "fuente": "meshtastic",
                 "rssi": None, "sf": None}
            return "mesh-" + partes[1].lstrip("!"), p
        return None

    def procesar(self, tema: str, datos: bytes, ahora: float | None = None) -> list:
        r = self.leer(tema, datos)
        if r is None:
            return []
        dev, p = r
        self.recibidas += 1
        p["t"] = round(time.time() if ahora is None else ahora, 3)
        salida = []
        if p.get("fijo", True):
            for v in self._valla_de(dev):
                ev = v.actualizar(p["lat"], p["lon"])
                if ev:
                    salida.append((f"rastreador/{dev}/alarma",
                                   json.dumps({"evento": ev, "valla": type(v).__name__.lower(),
                                               "lat": p["lat"], "lon": p["lon"], "t": p["t"]}), False))
            p["fuera_servidor"] = any(v.fuera for v in self._valla_de(dev))
        salida.insert(0, (f"rastreador/{dev}/posicion", json.dumps(p), True))
        return salida


def principal(argv=None) -> None:   # pragma: no cover - necesita un broker
    import paho.mqtt.client as mqtt
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--host", default="localhost")
    ap.add_argument("--puerto", type=int, default=1883)
    ap.add_argument("--valla", help="lat,lon,radio_m")
    a = ap.parse_args(argv)
    valla = None
    if a.valla:
        la, lo, ra = map(float, a.valla.split(","))
        valla = Circulo(la, lo, ra)
    s = Servidor(valla)

    def al_conectar(c, *_):
        for t in ("v3/+/devices/+/up", "libro/lora/+/rx", "malla/+/POSITION_APP"):
            c.subscribe(t, qos=1)

    def al_recibir(c, _u, msg):
        for tema, texto, ret in s.procesar(msg.topic, msg.payload):
            c.publish(tema, texto, qos=1, retain=ret)
            print(tema, texto)

    cli = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, "rastreador-servidor")
    cli.on_connect, cli.on_message = al_conectar, al_recibir
    cli.connect(a.host, a.puerto)
    cli.loop_forever()


if __name__ == "__main__":
    principal()
