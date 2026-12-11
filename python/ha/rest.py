"""Capítulo 62 — Cliente de la API REST de Home Assistant.

Cada petición lleva «Authorization: Bearer <token>», con un token de
larga duración (perfil → Seguridad). Documentación: developers.home-
assistant.io, «REST API». Uso desde la consola:
    python -m ha.rest --url http://ha.local:8123 estado sensor.x
    python -m ha.rest accion switch toggle switch.reles_salon_luz
    python -m ha.rest plantilla "{{ states('sun.sun') }}"
El token se lee de la variable de entorno HA_TOKEN.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from datetime import datetime, timezone

import requests


class ErrorHA(Exception):
    """Respuesta de error de Home Assistant (400, 401, 404…)."""


class ClienteREST:
    def __init__(self, url: str, token: str, tiempo: float = 10):
        self.url = url.rstrip("/")
        self.tiempo = tiempo
        self.sesion = requests.Session()
        self.sesion.headers.update({
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json"})

    def _pedir(self, metodo: str, ruta: str, **kw):
        r = self.sesion.request(metodo, self.url + ruta,
                                timeout=self.tiempo, **kw)
        if r.status_code >= 400:
            raise ErrorHA(f"{r.status_code} {ruta}: {r.text[:200]}")
        tipo = r.headers.get("Content-Type", "")
        return r.json() if "json" in tipo else r.text

    def comprobar(self) -> str:
        """GET /api/ → {"message": "API running."}"""
        return self._pedir("GET", "/api/")["message"]

    def estados(self) -> list[dict]:
        return self._pedir("GET", "/api/states")

    def estado(self, entidad: str) -> dict:
        return self._pedir("GET", f"/api/states/{entidad}")

    def accion(self, dominio: str, accion: str, **datos) -> list:
        """POST /api/services/<dominio>/<acción>: devuelve los estados
        que cambiaron por la acción."""
        return self._pedir("POST", f"/api/services/{dominio}/{accion}",
                           data=json.dumps(datos))

    def plantilla(self, texto: str) -> str:
        """POST /api/template: la plantilla resuelta, como texto."""
        return self._pedir("POST", "/api/template",
                           data=json.dumps({"template": texto}))

    def historial(self, entidad: str, desde: datetime) -> list[dict]:
        """GET /api/history/period/<desde>?filter_entity_id=…"""
        marca = desde.astimezone(timezone.utc).isoformat()
        datos = self._pedir("GET", f"/api/history/period/{marca}",
                            params={"filter_entity_id": entidad})
        return datos[0] if datos else []


def main(args: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--url", default="http://homeassistant.local:8123")
    sub = p.add_subparsers(dest="orden", required=True)
    sub.add_parser("estado").add_argument("entidad")
    a = sub.add_parser("accion")
    a.add_argument("dominio"), a.add_argument("accion")
    a.add_argument("entidad")
    sub.add_parser("plantilla").add_argument("texto")
    o = p.parse_args(args)
    cli = ClienteREST(o.url, os.environ["HA_TOKEN"])
    if o.orden == "estado":
        e = cli.estado(o.entidad)
        print(e["state"], e["attributes"].get("unit_of_measurement", ""))
    elif o.orden == "accion":
        for e in cli.accion(o.dominio, o.accion, entity_id=o.entidad):
            print(e["entity_id"], "→", e["state"])
    else:
        print(cli.plantilla(o.texto))
    return 0


if __name__ == "__main__":
    sys.exit(main())
