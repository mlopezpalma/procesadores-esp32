"""Transporte UDP: escucha los datagramas JSON que difunde 57b.

UDP no tiene conexión ni confirmación (capítulo 40): cada datagrama
llega entero o no llega, y puede llegar desordenado. Por eso cada
medida lleva t_ms: el PC cuenta los huecos y los desórdenes. Para
órdenes con respuesta, usa MQTT o HTTP.
"""
from __future__ import annotations

import socket
import threading

from .mensajes import Medida
from .transporte import Transporte


class TransporteUdp(Transporte):
    nombre = "udp"

    def __init__(self, direccion: str = "", puerto: int = 4210):
        super().__init__()
        self.direccion, self.puerto = direccion, puerto
        self.desordenadas = 0
        self._ultimo: dict[str, int] = {}     # id -> último t_ms
        self.s: socket.socket | None = None

    def abrir(self) -> "TransporteUdp":
        self.s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self.s.bind((self.direccion, self.puerto))   # "" = todas
        self.puerto = self.s.getsockname()[1]        # si era 0
        self.s.settimeout(0.2)
        threading.Thread(target=self._leer, daemon=True).start()
        return self

    def _leer(self) -> None:
        while not self._parar.is_set():
            try:
                datos, (ip, _) = self.s.recvfrom(1500)
            except (socket.timeout, OSError):
                continue
            try:
                m = Medida.de_json(datos)
            except ValueError:
                continue
            m.id = m.id or ip
            if m.t_ms < self._ultimo.get(m.id, -1):
                self.desordenadas += 1
            self._ultimo[m.id] = max(m.t_ms, self._ultimo.get(m.id, -1))
            self._entregar(m)

    def cerrar(self) -> None:
        super().cerrar()
        if self.s:
            self.s.close()
