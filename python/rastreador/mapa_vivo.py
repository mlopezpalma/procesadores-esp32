"""Mapa en vivo del rastreador en Python (capítulo 78).

Se suscribe a rastreador/+/posicion y, con cada posición nueva, reescribe un
mapa HTML de folium con la ruta de cada nodo, la geovalla y la última
posición. La página se recarga sola cada 10 s: ábrela una vez en el
navegador y déjala abierta.

Uso:  python -m rastreador.mapa_vivo --host localhost --salida rastreo.html \\
          [--valla 41.3870,2.1700,300]
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path


class Rutas:
    """Rutas por dispositivo, a partir de los JSON de rastreador/<dev>/posicion."""

    def __init__(self, maximo: int = 2000):
        self.puntos: dict[str, list] = {}
        self.ultimo: dict[str, dict] = {}
        self.maximo = maximo

    def meter(self, tema: str, texto) -> str | None:
        partes = tema.split("/")
        if len(partes) != 3 or partes[0] != "rastreador" or partes[2] != "posicion":
            return None
        p = json.loads(texto)
        if not p.get("fijo", True):
            return None
        dev = partes[1]
        ruta = self.puntos.setdefault(dev, [])
        ruta.append((p["lat"], p["lon"]))
        del ruta[:-self.maximo]
        self.ultimo[dev] = p
        return dev


def dibujar(rutas: Rutas, salida, valla=None, refresco_s: int = 10) -> Path:
    import folium
    todos = [q for r in rutas.puntos.values() for q in r]
    if not todos:
        raise ValueError("todavía no hay posiciones")
    m = folium.Map(location=todos[-1], zoom_start=16)
    for dev, ruta in rutas.puntos.items():
        folium.PolyLine(ruta, weight=3, tooltip=dev).add_to(m)
        p = rutas.ultimo[dev]
        texto = f"{dev}: {p.get('vel_kmh')} km/h, batería {p.get('bateria_v')} V"
        folium.Marker(ruta[-1], tooltip=texto).add_to(m)
    if valla:
        folium.Circle(valla[:2], radius=valla[2], fill=False, tooltip="geovalla").add_to(m)
    m.fit_bounds([min(todos), max(todos)])
    m.get_root().header.add_child(folium.Element(
        f'<meta http-equiv="refresh" content="{refresco_s}">'))
    salida = Path(salida)
    m.save(str(salida))
    return salida


def principal(argv=None) -> None:   # pragma: no cover - necesita un broker
    import paho.mqtt.client as mqtt
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--host", default="localhost")
    ap.add_argument("--puerto", type=int, default=1883)
    ap.add_argument("--salida", default="rastreo.html")
    ap.add_argument("--valla")
    a = ap.parse_args(argv)
    valla = tuple(map(float, a.valla.split(","))) if a.valla else None
    rutas = Rutas()

    def al_recibir(_c, _u, msg):
        if rutas.meter(msg.topic, msg.payload):
            dibujar(rutas, a.salida, valla)

    cli = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
    cli.on_connect = lambda c, *_: c.subscribe("rastreador/+/posicion")
    cli.on_message = al_recibir
    cli.connect(a.host, a.puerto)
    cli.loop_forever()


if __name__ == "__main__":
    principal()
