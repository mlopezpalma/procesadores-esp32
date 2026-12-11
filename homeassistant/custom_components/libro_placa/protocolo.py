"""Capítulo 62 — El protocolo de la placa 62a, sin Home Assistant.

Funciones puras: las usa la integración y las prueba pytest en el PC
(tests/test_homeassistant.py) contra la placa simulada.
"""
from __future__ import annotations

import json

VALORES_RELE = ("ON", "OFF", "TOGGLE")


def mensaje_auth(ficha: str) -> str:
    """Primer mensaje por el WebSocket: sin él, la placa no habla."""
    return json.dumps({"tipo": "auth", "ficha": ficha})


def cuerpo_rele(valor: str) -> str:
    """Cuerpo del POST /api/rele."""
    if valor not in VALORES_RELE:
        raise ValueError(f"valor del relé: {valor!r}")
    return json.dumps({"estado": valor})


def leer_estado(texto: str) -> dict | None:
    """Mensaje de estado de la placa, o None si no lo es o está mal."""
    try:
        m = json.loads(texto)
    except ValueError:
        return None
    if not isinstance(m, dict) or m.get("tipo") != "estado":
        return None
    if not isinstance(m.get("rele"), bool):
        return None
    if not isinstance(m.get("temp"), (int, float)):
        return None
    return {"temp": float(m["temp"]), "rele": m["rele"],
            "rssi": m.get("rssi"), "cambios": m.get("cambios")}
