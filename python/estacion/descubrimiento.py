"""Descubrimiento de Home Assistant para la estación 73a.

La misma carga «por dispositivo» que el capítulo 43 (mqtt/ha.py),
con siete sensores que leen el mismo JSON de libro/<placa>/meteo.
El firmware la construye con la tabla de src/ha.cpp; la prueba
comprueba que las dos tablas coinciden.

Una estación que duerme no puede tener testamento (last will): el
broker lo publicaría cada vez que se duerme. En su lugar, cada
sensor lleva expire_after: si en ese tiempo no llega un dato, Home
Assistant lo marca «no disponible».
"""
from __future__ import annotations

from ha.comprobar import slug
from mqtt.ha import PREFIJO

NOMBRE = "Estación meteorológica"
# clave, nombre, device_class y unidad
SENSORES = [
    ("t", "Temperatura", "temperature", "°C"),
    ("hr", "Humedad", "humidity", "%"),
    ("p", "Presión", "atmospheric_pressure", "hPa"),
    ("co2", "CO2", "carbon_dioxide", "ppm"),
    ("lux", "Luz", "illuminance", "lx"),
    ("vbat", "Batería", "voltage", "V"),
    ("rssi", "Señal WiFi", "signal_strength", "dBm"),
]


def tema_config(placa: str) -> str:
    return f"{PREFIJO}/device/meteo_{placa}/config"


def carga(placa: str, periodo_s: int = 300, version: str = "1.0"
          ) -> dict:
    uid = f"meteo_{placa}"
    comps = {}
    for clave, nombre, clase, unidad in SENSORES:
        comps[clave] = {
            "platform": "sensor", "unique_id": f"{uid}_{clave}",
            "name": nombre, "device_class": clase,
            "unit_of_measurement": unidad,
            "state_class": "measurement",
            "state_topic": f"libro/{placa}/meteo",
            "expire_after": 3 * periodo_s,
            "value_template": "{{ value_json.%s }}" % clave,
        }
    return {
        "device": {"identifiers": [uid], "name": NOMBRE,
                   "manufacturer": "Libro ESP32",
                   "model": "Estación 73a", "sw_version": version},
        "origin": {"name": "libro-esp32", "sw_version": version},
        "qos": 1,
        "components": comps,
    }


def entidad(clave: str) -> str:
    """El entity_id que Home Assistant da a cada sensor: el nombre
    del dispositivo y el de la entidad, en minúsculas, sin acentos y
    con «_» (compruébalo en Ajustes → Entidades)."""
    nombre = dict((c, n) for c, n, *_ in SENSORES)[clave]
    return "sensor." + slug(f"{NOMBRE} {nombre}")
