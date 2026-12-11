"""Transporte WebSocket (websockets 16) con el servidor de 41b.

Un WebSocket es una conexión TCP que empieza como HTTP y se queda
abierta en los dos sentidos (capítulo 41): la placa empuja cada
medida sin que nadie pregunte. 41b envía su estado en JSON
({"uptime_s", "temperatura", "led"}) y acepta {"led": true|false};
no confirma las órdenes, así que enviar() solo dice que salió.
"""
from __future__ import annotations

import json
import threading

from websockets.exceptions import ConnectionClosed
from websockets.sync.client import connect

from .mensajes import Medida, Orden, Respuesta
from .transporte import Transporte


class TransporteWs(Transporte):
    nombre = "ws"

    def __init__(self, url: str, plazo: float = 5.0):
        super().__init__()
        self.url, self.plazo = url, plazo
        self.ws = None

    def abrir(self) -> "TransporteWs":
        self.ws = connect(self.url, open_timeout=self.plazo)
        threading.Thread(target=self._leer, daemon=True).start()
        return self

    def _leer(self) -> None:
        while not self._parar.is_set():
            try:
                texto = self.ws.recv(timeout=0.2)
            except TimeoutError:
                continue
            except ConnectionClosed:
                return
            try:
                self._entregar(Medida.de_json(texto))
            except ValueError:
                continue

    def enviar(self, orden: Orden, plazo: float | None = None
               ) -> Respuesta:
        if orden.codigo != "led":
            raise NotImplementedError("41b solo entiende el LED")
        self.ws.send(json.dumps({"led": bool(orden.valor)}))
        return Respuesta(True, "enviada (41b no confirma)")

    def cerrar(self) -> None:
        super().cerrar()
        if self.ws:
            self.ws.close()
