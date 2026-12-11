"""La interfaz común de todos los caminos y la fábrica conectar().

Cada transporte tiene un hilo que recibe, convierte los bytes en
objetos Medida y los entrega de dos formas: a las funciones
registradas con al_medir() (útil en una aplicación con ventana) y
a una cola que se lee con siguiente() o medidas() (útil en un
programa de línea de órdenes o en una prueba).

    with conectar("mqtt://127.0.0.1/a1b2c3") as t:
        print(t.siguiente(plazo=5))
        print(t.enviar(Orden("led", 1)))
"""
from __future__ import annotations

import queue
import threading
import time
from typing import Callable, Iterator
from urllib.parse import urlsplit

from .mensajes import Medida, Orden, Respuesta


class Transporte:
    nombre = "?"

    def __init__(self, max_cola: int = 1000) -> None:
        self.cola: queue.Queue = queue.Queue(max_cola)
        self._oyentes: list[Callable[[Medida], None]] = []
        self._parar = threading.Event()
        self.recibidas = 0

    # ---- recepción
    def al_medir(self, funcion: Callable[[Medida], None]) -> None:
        self._oyentes.append(funcion)

    def _entregar(self, m: Medida) -> None:
        m.origen = self.nombre
        self.recibidas += 1
        for f in self._oyentes:
            f(m)                       # en el hilo del transporte
        try:
            self.cola.put_nowait(m)
        except queue.Full:             # nadie lee: se tira la más vieja
            self.cola.get_nowait()
            self.cola.put_nowait(m)

    def siguiente(self, plazo: float = 2.0) -> Medida | None:
        try:
            return self.cola.get(timeout=plazo)
        except queue.Empty:
            return None

    def medidas(self, segundos: float | None = None
                ) -> Iterator[Medida]:
        fin = None if segundos is None else time.monotonic() + segundos
        while fin is None or time.monotonic() < fin:
            m = self.siguiente(0.2)
            if m is not None:
                yield m

    # ---- órdenes
    def enviar(self, orden: Orden, plazo: float = 2.0) -> Respuesta:
        raise NotImplementedError(f"{self.nombre}: solo recibe")

    # ---- ciclo de vida
    def abrir(self) -> "Transporte":
        return self

    def cerrar(self) -> None:
        self._parar.set()

    def __enter__(self) -> "Transporte":
        return self.abrir()

    def __exit__(self, *exc) -> None:
        self.cerrar()


def conectar(url: str, **opciones) -> Transporte:
    """Elige el transporte por el esquema de la URL:

      serie:auto  serie:/dev/ttyACM0  serie:COM5
      mqtt://host[:puerto]/<id de placa o +>
      udp://[dirección]:puerto           (escucha la difusión)
      http://host[:puerto]               (API de 57b)
      ws://host[:puerto]/ws              (WebSocket de 41b)
      coap://host[:puerto]               (recursos de 49d)
      ble:auto  ble:<dirección>          (servicio de 45b)
    Las bibliotecas de cada uno se importan solo si se usan.
    """
    if url.startswith(("serie:", "ble:")):
        esquema, resto = url.split(":", 1)
    else:
        partes = urlsplit(url)
        esquema, resto = partes.scheme, partes
    if esquema == "serie":
        from .serie import TransporteSerie
        return TransporteSerie(resto, **opciones)
    if esquema == "mqtt":
        from .mqtt import TransporteMqtt
        return TransporteMqtt(resto.hostname, resto.port or 1883,
                              resto.path.strip("/") or "+", **opciones)
    if esquema == "udp":
        from .udp import TransporteUdp
        return TransporteUdp(resto.hostname or "", resto.port or 4210,
                             **opciones)
    if esquema in ("http", "https"):
        from .http import TransporteHttp
        return TransporteHttp(url, **opciones)
    if esquema in ("ws", "wss"):
        from .ws import TransporteWs
        return TransporteWs(url, **opciones)
    if esquema == "coap":
        from .coap import TransporteCoap
        return TransporteCoap(resto.hostname, resto.port or 5683,
                              **opciones)
    if esquema == "ble":
        from .ble import TransporteBle
        return TransporteBle(resto, **opciones)
    raise ValueError(f"esquema desconocido: {url}")
