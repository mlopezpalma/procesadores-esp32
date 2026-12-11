"""Transporte HTTP (requests 2.34) contra la API de 57b.

HTTP es petición y respuesta: la placa no puede avisar, así que el
PC pregunta cada `periodo` segundos (sondeo). Es lo más sencillo de
depurar (un navegador o curl bastan), pero cada medida cuesta una
conexión TCP salvo que la sesión la reutilice, como aquí.

    GET  /api/medida   -> {"id", "t_ms", "temp", "led"}
    POST /api/orden    «led 1» -> 200 «ok led 1» o 400 «error ...»
"""
from __future__ import annotations

import threading

import requests

from .mensajes import Medida, Orden, Respuesta
from .transporte import Transporte


class TransporteHttp(Transporte):
    nombre = "http"

    def __init__(self, base: str, periodo: float = 1.0,
                 plazo: float = 3.0):
        super().__init__()
        self.base, self.periodo, self.plazo = base.rstrip("/"), \
            periodo, plazo
        self.sesion = requests.Session()   # reutiliza la conexión
        self.fallos = 0

    def abrir(self) -> "TransporteHttp":
        threading.Thread(target=self._sondear, daemon=True).start()
        return self

    def _sondear(self) -> None:
        while not self._parar.is_set():
            try:
                r = self.sesion.get(f"{self.base}/api/medida",
                                    timeout=self.plazo)
                r.raise_for_status()
                self._entregar(Medida.de_json(r.content))
            except (requests.RequestException, ValueError):
                self.fallos += 1       # placa reiniciando, WiFi...
            self._parar.wait(self.periodo)

    def enviar(self, orden: Orden, plazo: float | None = None
               ) -> Respuesta:
        r = self.sesion.post(f"{self.base}/api/orden",
                             data=orden.texto().encode(),
                             headers={"Content-Type": "text/plain"},
                             timeout=plazo or self.plazo)
        return Respuesta(r.status_code == 200, r.text)

    def cerrar(self) -> None:
        super().cerrar()
        self.sesion.close()
