"""Controla Zigbee2MQTT desde Python por sus temas MQTT (capítulo 48).

Zigbee2MQTT (Z2M) traduce cada dispositivo Zigbee a temas MQTT:
- `zigbee2mqtt/<nombre>`: estado del dispositivo en JSON (lo publica);
- `zigbee2mqtt/<nombre>/set`: órdenes en JSON, p. ej. {"state": "ON"};
- `zigbee2mqtt/<nombre>/get`: pide leer atributos: {"state": ""};
- `zigbee2mqtt/bridge/state`: {"state": "online"} retenido;
- `zigbee2mqtt/bridge/devices`: lista de dispositivos, retenida;
- `zigbee2mqtt/bridge/request/<orden>` y `.../response/<orden>`:
  peticiones al puente con un campo `transaction` que vuelve en la
  respuesta: `permit_join` ({"time": 120}), `install_code/add`
  ({"value": …}) y `device/ota_update/update` ({"id": …, "url": …}).
Fuentes: «MQTT Topics and Messages» y «OTA updates», documentación
de Zigbee2MQTT 2.x.

Uso desde la terminal:
    python -m zigbee.z2m --host 192.168.1.10 dispositivos
    python -m zigbee.z2m poner salon/bombilla state=ON brightness=128
    python -m zigbee.z2m unir 120
"""
from __future__ import annotations

import itertools
import json
import threading
import time
from typing import Callable

import paho.mqtt.client as mqtt


class ErrorZ2M(RuntimeError):
    """El puente no contestó o contestó con error."""


class Zigbee2MQTT:
    def __init__(self, host: str = "127.0.0.1", puerto: int = 1883,
                 base: str = "zigbee2mqtt", usuario: str | None = None,
                 clave: str | None = None):
        self.base = base
        self._ultimos: dict[str, dict] = {}   # tema → último JSON
        self._oyentes: dict[str, list[Callable[[dict], None]]] = {}
        self._cond = threading.Condition()
        self._transaccion = itertools.count(1)
        self.c = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
        if usuario:
            self.c.username_pw_set(usuario, clave)
        self.c.on_message = self._mensaje
        listo = threading.Event()
        self.c.on_subscribe = lambda *a: listo.set()
        self.c.connect(host, puerto)
        self.c.loop_start()
        self.c.subscribe(f"{base}/#", 1)
        if not listo.wait(5):
            raise ErrorZ2M("el broker no confirmó la suscripción")

    # --- recepción (hilo de paho) ---------------------------------
    def _mensaje(self, cliente, datos, m):
        try:
            carga = json.loads(m.payload or b"null")
        except ValueError:
            carga = {"texto": m.payload.decode(errors="replace")}
        tema = m.topic[len(self.base) + 1:]
        with self._cond:
            self._ultimos[tema] = carga
            self._cond.notify_all()
        for f in self._oyentes.get(tema, []):
            f(carga)

    def _esperar(self, tema, segundos, condicion=lambda c: True):
        fin = time.monotonic() + segundos
        with self._cond:
            while True:
                c = self._ultimos.get(tema)
                if c is not None and condicion(c):
                    return c
                resto = fin - time.monotonic()
                if resto <= 0:
                    raise ErrorZ2M(f"sin respuesta en {tema}")
                self._cond.wait(resto)

    # --- puente ----------------------------------------------------
    def estado_puente(self, segundos: float = 3) -> str:
        return self._esperar("bridge/state", segundos)["state"]

    def dispositivos(self, segundos: float = 3) -> list[dict]:
        return self._esperar("bridge/devices", segundos)

    def peticion(self, orden: str, datos: dict, segundos=5.0) -> dict:
        """bridge/request/<orden> y su respuesta (misma transacción)."""
        t = next(self._transaccion)
        self.c.publish(f"{self.base}/bridge/request/{orden}",
                       json.dumps({**datos, "transaction": t}), qos=1)
        r = self._esperar(f"bridge/response/{orden}", segundos,
                          lambda c: c.get("transaction") == t)
        if r.get("status") != "ok":
            raise ErrorZ2M(r.get("error", "error sin descripción"))
        return r["data"]

    def permitir_union(self, segundos: int = 120) -> dict:
        """Abre la red a dispositivos nuevos (0 la cierra)."""
        return self.peticion("permit_join", {"time": segundos})

    def anadir_codigo_instalacion(self, codigo: str) -> dict:
        """Código de instalación de un aparato (texto de su QR)."""
        return self.peticion("install_code/add", {"value": codigo})

    def actualizar_ota(self, nombre: str, url: str | None = None,
                       segundos: float = 30) -> dict:
        """Actualización OTA; con url, desde ese archivo .ota."""
        datos = {"id": nombre} | ({"url": url} if url else {})
        return self.peticion("device/ota_update/update", datos,
                             segundos)

    # --- dispositivos ----------------------------------------------
    def poner(self, nombre: str, **campos) -> None:
        self.c.publish(f"{self.base}/{nombre}/set",
                       json.dumps(campos), qos=1)

    def leer(self, nombre: str, campo: str, segundos: float = 5):
        """Pide /get y espera un estado nuevo que traiga el campo."""
        with self._cond:
            self._ultimos.pop(nombre, None)
        self.c.publish(f"{self.base}/{nombre}/get",
                       json.dumps({campo: ""}), qos=1)
        estado = self._esperar(nombre, segundos, lambda c: campo in c)
        return estado[campo]

    def estado(self, nombre: str, segundos: float = 3) -> dict:
        return self._esperar(nombre, segundos)

    def al_cambiar(self, nombre: str, funcion) -> None:
        """funcion(estado) se llama con cada estado nuevo de nombre."""
        self._oyentes.setdefault(nombre, []).append(funcion)

    def cerrar(self) -> None:
        self.c.loop_stop()
        self.c.disconnect()


def _valor(texto: str):
    """«ON» → "ON", «128» → 128, «21.5» → 21.5."""
    for tipo in (int, float):
        try:
            return tipo(texto)
        except ValueError:
            pass
    return texto


def main(argv: list[str] | None = None) -> int:
    import argparse
    ap = argparse.ArgumentParser(description="Zigbee2MQTT por MQTT")
    ap.add_argument("--host", default="127.0.0.1")
    ap.add_argument("--puerto", type=int, default=1883)
    ap.add_argument("--base", default="zigbee2mqtt")
    sub = ap.add_subparsers(dest="orden", required=True)
    sub.add_parser("dispositivos")
    u = sub.add_parser("unir")
    u.add_argument("segundos", type=int)
    p = sub.add_parser("poner")
    p.add_argument("nombre")
    p.add_argument("campos", nargs="+")
    g = sub.add_parser("leer")
    g.add_argument("nombre")
    g.add_argument("campo")
    a = ap.parse_args(argv)
    z = Zigbee2MQTT(a.host, a.puerto, a.base)
    try:
        if a.orden == "dispositivos":
            for d in z.dispositivos():
                print(f"{d.get('friendly_name'):24} "
                      f"{d.get('type'):12} {d.get('ieee_address')}")
        elif a.orden == "unir":
            print(z.permitir_union(a.segundos))
        elif a.orden == "poner":
            pares = (c.split("=", 1) for c in a.campos)
            z.poner(a.nombre, **{k: _valor(v) for k, v in pares})
        elif a.orden == "leer":
            print(z.leer(a.nombre, a.campo))
    finally:
        z.cerrar()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
