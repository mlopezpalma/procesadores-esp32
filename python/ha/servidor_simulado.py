"""Capítulo 62 — Un Home Assistant simulado para las pruebas.

Imita lo justo de las API REST y WebSocket documentadas: el token,
los estados, unas pocas acciones (switch, cover, light), plantillas
con Jinja2, el historial y los eventos state_changed. Diferencia
deliberada: el WebSocket escucha en otro puerto (el de verdad usa el
mismo, en /api/websocket), porque así basta la biblioteca estándar
para el HTTP.
"""
from __future__ import annotations

import json
import threading
import uuid
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

import jinja2
from websockets.sync.server import serve

VERSION = "2026.12.0"
ACCIONES = {   # (dominio, acción) → nuevo estado (None = conmutar)
    ("switch", "turn_on"): "on", ("switch", "turn_off"): "off",
    ("switch", "toggle"): None, ("light", "turn_on"): "on",
    ("light", "turn_off"): "off", ("light", "toggle"): None,
    ("cover", "open_cover"): "open", ("cover", "close_cover"): "closed",
}


def _ahora() -> str:
    return datetime.now(timezone.utc).isoformat()


class Casa:
    """Los estados, su historial y quién escucha los cambios."""

    def __init__(self, token: str, estados: dict[str, str]):
        self.token = token
        self.cerrojo = threading.Lock()
        self.estados: dict[str, dict] = {}
        self.historial: dict[str, list[dict]] = {}
        self.oyentes: list = []           # funciones(evento)
        for ent, valor in estados.items():
            self.poner(ent, valor)

    def poner(self, ent: str, valor: str, attrs: dict | None = None):
        with self.cerrojo:
            antes = self.estados.get(ent)
            nuevo = {"entity_id": ent, "state": str(valor),
                     "attributes": attrs or {"friendly_name": ent},
                     "last_changed": _ahora(), "last_updated": _ahora(),
                     "context": {"id": uuid.uuid4().hex,
                                 "parent_id": None, "user_id": None}}
            self.estados[ent] = nuevo
            self.historial.setdefault(ent, []).append(nuevo)
            oyentes = list(self.oyentes)
        evento = {"event_type": "state_changed", "time_fired": _ahora(),
                  "origin": "LOCAL",
                  "data": {"entity_id": ent, "old_state": antes,
                           "new_state": nuevo}}
        for o in oyentes:
            o(evento)
        return nuevo

    def accion(self, dominio: str, accion: str, entidades) -> list[dict]:
        if (dominio, accion) not in ACCIONES:
            raise KeyError(f"Service {dominio}.{accion} not found")
        if isinstance(entidades, str):
            entidades = [entidades]
        cambiados = []
        for ent in entidades:
            if ent not in self.estados:
                raise KeyError(f"entity {ent} not found")
            valor = ACCIONES[(dominio, accion)]
            if valor is None:
                valor = "off" if self.estados[ent]["state"] == "on" else "on"
            cambiados.append(self.poner(ent, valor))
        return cambiados

    def plantilla(self, texto: str) -> str:
        """Jinja2 con las funciones de Home Assistant que usa el libro."""
        def states(ent):
            e = self.estados.get(ent)
            return e["state"] if e else "unknown"

        def a_float(v, default=jinja2.Undefined):
            try:
                return float(v)
            except (TypeError, ValueError):
                if default is jinja2.Undefined:
                    raise ValueError(f"float got invalid input '{v}'")
                return default
        entorno = jinja2.Environment(undefined=jinja2.StrictUndefined)
        entorno.filters["float"] = a_float
        entorno.globals.update(
            states=states,
            is_state=lambda e, v: states(e) == v,
            has_value=lambda e: states(e) not in ("unknown",
                                                  "unavailable"),
            state_attr=lambda e, a: (self.estados.get(e) or {}).get(
                "attributes", {}).get(a))
        return entorno.from_string(texto).render().strip()


def _manejador(casa: Casa):
    class Manejador(BaseHTTPRequestHandler):
        def log_message(self, *a):        # sin ruido en las pruebas
            pass

        def _responder(self, codigo: int, cuerpo, tipo="application/json"):
            datos = (json.dumps(cuerpo) if tipo == "application/json"
                     else str(cuerpo)).encode()
            self.send_response(codigo)
            self.send_header("Content-Type", f"{tipo}; charset=utf-8")
            self.send_header("Content-Length", str(len(datos)))
            self.end_headers()
            self.wfile.write(datos)

        def _autorizado(self) -> bool:
            if self.headers.get("Authorization") == f"Bearer {casa.token}":
                return True
            self._responder(401, "401: Unauthorized", "text/plain")
            return False

        def do_GET(self):
            if not self._autorizado():
                return
            u = urlparse(self.path)
            if u.path == "/api/":
                return self._responder(200, {"message": "API running."})
            if u.path == "/api/states":
                return self._responder(200, list(casa.estados.values()))
            if u.path.startswith("/api/states/"):
                e = casa.estados.get(u.path.rsplit("/", 1)[1])
                if e is None:
                    return self._responder(404, {"message": "Entity not found."})
                return self._responder(200, e)
            if u.path.startswith("/api/history/period/"):
                ent = parse_qs(u.query).get("filter_entity_id", [""])[0]
                return self._responder(200, [casa.historial.get(ent, [])])
            self._responder(404, "404: Not Found", "text/plain")

        def do_POST(self):
            if not self._autorizado():
                return
            n = int(self.headers.get("Content-Length", 0))
            try:
                datos = json.loads(self.rfile.read(n) or b"{}")
            except ValueError:
                return self._responder(400, {"message": "Invalid JSON."})
            partes = urlparse(self.path).path.split("/")
            if self.path == "/api/template":
                try:
                    return self._responder(200, casa.plantilla(
                        datos["template"]), "text/plain")
                except Exception as err:  # noqa: BLE001
                    return self._responder(400, {"message": f"Error "
                                           f"rendering template: {err}"})
            if len(partes) == 5 and partes[2] == "services":
                try:
                    return self._responder(200, casa.accion(
                        partes[3], partes[4], datos.get("entity_id", [])))
                except KeyError as err:
                    return self._responder(400, {"message": str(err)})
            self._responder(404, "404: Not Found", "text/plain")
    return Manejador


def _sesion_ws(casa: Casa, conn) -> None:
    """Una conexión WebSocket: autenticación y después órdenes."""
    conn.send(json.dumps({"type": "auth_required", "ha_version": VERSION}))
    m = json.loads(conn.recv())
    if m.get("type") != "auth" or m.get("access_token") != casa.token:
        conn.send(json.dumps({"type": "auth_invalid",
                              "message": "Invalid access token or password"}))
        conn.close()
        return
    conn.send(json.dumps({"type": "auth_ok", "ha_version": VERSION}))
    subs: list = []

    def resultado(n, ok=True, res=None, codigo="", texto=""):
        r = {"id": n, "type": "result", "success": ok}
        if ok:
            r["result"] = res
        else:
            r["error"] = {"code": codigo, "message": texto}
        conn.send(json.dumps(r))
    try:
        for texto in conn:
            m = json.loads(texto)
            n, tipo = m.get("id"), m.get("type")
            if tipo == "ping":
                conn.send(json.dumps({"id": n, "type": "pong"}))
            elif tipo == "get_states":
                resultado(n, res=list(casa.estados.values()))
            elif tipo == "call_service":
                try:
                    ent = (m.get("target") or {}).get("entity_id") or \
                        (m.get("service_data") or {}).get("entity_id", [])
                    casa.accion(m["domain"], m["service"], ent)
                    resultado(n, res={"context": {"id": uuid.uuid4().hex},
                                      "response": None})
                except KeyError as err:
                    resultado(n, False, codigo="not_found", texto=str(err))
            elif tipo == "subscribe_events":
                tipo_ev = m.get("event_type")

                def oyente(ev, n=n, tipo_ev=tipo_ev):
                    if tipo_ev in (None, ev["event_type"]):
                        conn.send(json.dumps({"id": n, "type": "event",
                                              "event": ev}))
                subs.append(oyente)
                with casa.cerrojo:
                    casa.oyentes.append(oyente)
                resultado(n)
            else:
                resultado(n, False, codigo="unknown_command",
                          texto="Unknown command.")
    except Exception:  # noqa: BLE001  conexión cerrada por el cliente
        pass
    finally:
        with casa.cerrojo:
            for o in subs:
                casa.oyentes.remove(o)


class HASimulado:
    """Arranca el HTTP y el WebSocket en hilos; se usa con «with»."""

    def __init__(self, token: str = "token-de-prueba",
                 estados: dict[str, str] | None = None):
        self.casa = Casa(token, estados or {})
        self.http = ThreadingHTTPServer(("127.0.0.1", 0),
                                        _manejador(self.casa))
        self.ws = serve(lambda c: _sesion_ws(self.casa, c),
                        "127.0.0.1", 0)
        self.url = f"http://127.0.0.1:{self.http.server_address[1]}"
        self.url_ws = (f"ws://127.0.0.1:{self.ws.socket.getsockname()[1]}"
                       "/api/websocket")

    def __enter__(self):
        for f in (self.http.serve_forever, self.ws.serve_forever):
            threading.Thread(target=f, daemon=True).start()
        return self

    def __exit__(self, *exc):
        self.http.shutdown()
        self.ws.shutdown()
