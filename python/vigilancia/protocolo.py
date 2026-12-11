"""Temas y mensajes de la cámara 76a (espejo de protocolo.h).

libro/<id>/vigilancia/disponible  online | offline (retenido; LWT)
                     /estado      JSON retenido
                     /evento      JSON, QoS 1: inicio y fin
                     /foto        JPEG, QoS 1, sin retener
                     /orden       armar | desarmar
"""
from __future__ import annotations

import json
from dataclasses import dataclass

RAIZ, SERVICIO = "libro", "vigilancia"
T_DISPONIBLE, T_ESTADO, T_EVENTO = "/disponible", "/estado", "/evento"
T_FOTO, T_ORDEN = "/foto", "/orden"
SUSCRIPCION = f"{RAIZ}/+/{SERVICIO}/#"

# Abreviaturas del descubrimiento que usa avisos.cpp, con su nombre
# largo (documentación de la integración MQTT de Home Assistant).
ABREVIATURAS = {
    "dev": "device", "ids": "identifiers", "mf": "manufacturer",
    "mdl": "model", "o": "origin", "avty_t": "availability_topic",
    "cmps": "components", "p": "platform", "uniq_id": "unique_id",
    "dev_cla": "device_class", "stat_t": "state_topic",
    "val_tpl": "value_template", "t": "topic",
    "cmd_t": "command_topic", "pl_on": "payload_on",
    "pl_off": "payload_off",
}


def base(id_placa: str) -> str:
    return f"{RAIZ}/{id_placa}/{SERVICIO}"


def partir(tema: str) -> tuple[str, str] | None:
    """«libro/a1b2c3/vigilancia/foto» → ("a1b2c3", "foto")."""
    p = tema.split("/")
    if len(p) != 4 or p[0] != RAIZ or p[2] != SERVICIO:
        return None
    return p[1], p[3]


@dataclass
class Evento:
    evento: int
    tipo: str          # inicio | fin
    t: int             # s UTC, 0 sin hora
    p: float
    fotos: int
    dur_s: int


def evento_json(e: Evento) -> str:
    """Mismo texto que jsonEvento() en la placa."""
    return (f'{{"evento":{e.evento},"tipo":"{e.tipo}","t":{e.t},'
            f'"p":{e.p:.2f},"fotos":{e.fotos},"dur_s":{e.dur_s}}}')


def leer_evento(carga: bytes | str) -> Evento:
    d = json.loads(carga)
    if d.get("tipo") not in ("inicio", "fin"):
        raise ValueError("tipo de evento desconocido")
    return Evento(int(d["evento"]), d["tipo"], int(d["t"]),
                  float(d["p"]), int(d["fotos"]), int(d["dur_s"]))


def estado_json(armada=True, privada=False, persona=False, eventos=0,
                sd_libre_mb=0.0, ms_inferencia=0) -> str:
    b = lambda x: "true" if x else "false"  # noqa: E731
    return (f'{{"armada":{b(armada)},"privada":{b(privada)},'
            f'"persona":{b(persona)},"eventos":{eventos},'
            f'"sd_libre_mb":{sd_libre_mb:.0f},'
            f'"ms_inferencia":{ms_inferencia}}}')


def descubrimiento(id_placa: str) -> tuple[str, dict]:
    """Tema y carga abreviada del descubrimiento, como avisos.cpp."""
    u, b = f"vig_{id_placa}", base(id_placa)
    carga = {
        "dev": {"ids": [u], "name": f"Cámara {id_placa}",
                "mf": "Libro ESP32", "mdl": "76a"},
        "o": {"name": "libro-esp32"},
        "avty_t": b + T_DISPONIBLE, "qos": 1,
        "cmps": {
            "persona": {"p": "binary_sensor", "uniq_id": u + "_p",
                        "name": "Persona", "dev_cla": "occupancy",
                        "stat_t": b + T_ESTADO,
                        "val_tpl": "{{ 'ON' if value_json.persona "
                                   "else 'OFF' }}"},
            "foto": {"p": "camera", "uniq_id": u + "_f",
                     "name": "Última foto", "t": b + T_FOTO},
            "armada": {"p": "switch", "uniq_id": u + "_a",
                       "name": "Armada", "cmd_t": b + T_ORDEN,
                       "pl_on": "armar", "pl_off": "desarmar",
                       "stat_t": b + T_ESTADO,
                       "val_tpl": "{{ 'armar' if value_json.armada "
                                  "else 'desarmar' }}"},
        },
    }
    return f"homeassistant/device/{u}/config", carga


def expandir(d):
    """Sustituye las abreviaturas por los nombres largos."""
    if isinstance(d, dict):
        return {ABREVIATURAS.get(k, k): expandir(v)
                for k, v in d.items()}
    if isinstance(d, list):
        return [expandir(v) for v in d]
    return d
