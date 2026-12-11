"""Capítulo 62 — Cliente de la API WebSocket de Home Assistant.

Una conexión a /api/websocket que no se cierra: primero la fase de
autenticación (auth_required → auth → auth_ok) y después órdenes con
un «id» que crece; la respuesta trae el mismo «id». Los eventos de
una suscripción llegan con el «id» de la orden subscribe_events.
Documentación: developers.home-assistant.io, «WebSocket API».
"""
from __future__ import annotations

import itertools
import json
from typing import Iterator

from websockets.sync.client import connect


class ErrorWS(Exception):
    """«success»: false, o autenticación rechazada."""


class ClienteWS:
    def __init__(self, url_ws: str, token: str, tiempo: float = 10):
        self.ws = connect(url_ws, open_timeout=tiempo)
        self.tiempo = tiempo
        self.ids = itertools.count(1)
        self.pendientes: list[dict] = []   # eventos llegados de más
        self.ultimo_id = 0
        hola = self._leer()
        if hola.get("type") != "auth_required":
            raise ErrorWS(f"esperaba auth_required: {hola}")
        self.version = hola.get("ha_version")
        self.ws.send(json.dumps({"type": "auth",
                                 "access_token": token}))
        r = self._leer()
        if r.get("type") != "auth_ok":
            self.ws.close()
            raise ErrorWS(r.get("message", "auth_invalid"))

    def _leer(self) -> dict:
        return json.loads(self.ws.recv(timeout=self.tiempo))

    def orden(self, tipo: str, **campos) -> object:
        """Manda una orden y espera su «result» (guarda los eventos
        que lleguen mientras tanto)."""
        n = self.ultimo_id = next(self.ids)
        self.ws.send(json.dumps({"id": n, "type": tipo, **campos}))
        while True:
            m = self._leer()
            if m.get("id") == n and m["type"] in ("result", "pong"):
                if m["type"] == "pong":
                    return "pong"
                if not m["success"]:
                    raise ErrorWS(f"{m['error']['code']}: "
                                  f"{m['error']['message']}")
                return m["result"]
            self.pendientes.append(m)

    def estados(self) -> list[dict]:
        return self.orden("get_states")

    def accion(self, dominio: str, accion: str, entidad: str,
               **datos) -> dict:
        return self.orden("call_service", domain=dominio,
                          service=accion, service_data=datos,
                          target={"entity_id": entidad})

    def ping(self) -> str:
        return self.orden("ping")

    def cambios(self, entidades: set[str] | None = None
                ) -> Iterator[tuple[str, str, str]]:
        """Se suscribe a state_changed y va dando (entidad, antes,
        después). Si se pasan entidades, filtra por ellas."""
        self.orden("subscribe_events", event_type="state_changed")
        sub = self.ultimo_id              # los eventos traen este id
        while True:
            m = (self.pendientes.pop(0) if self.pendientes
                 else self._leer())
            if m.get("id") != sub or m.get("type") != "event":
                continue
            d = m["event"]["data"]
            if entidades and d["entity_id"] not in entidades:
                continue
            antes = (d.get("old_state") or {}).get("state")
            despues = (d.get("new_state") or {}).get("state")
            yield d["entity_id"], antes, despues

    def cerrar(self) -> None:
        self.ws.close()
