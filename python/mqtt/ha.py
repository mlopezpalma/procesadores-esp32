"""Descubrimiento de Home Assistant por MQTT: carga «por dispositivo».

Formato de la documentación de la integración MQTT de Home Assistant
(home-assistant.io/integrations/mqtt, «Device discovery payload»):

- tema: <prefijo>/device/<id_objeto>/config, prefijo «homeassistant»;
- en la raíz, las opciones comunes: «device», «origin» y la
  disponibilidad; en «components» (abreviado «cmps»), una entrada
  por entidad con su «platform» («p») y un «unique_id» único.
- Una carga vacía y retenida en el mismo tema borra el dispositivo.

El proyecto 43a publica la misma carga desde el ESP32.
"""
from __future__ import annotations

import json

PREFIJO = "homeassistant"


def tema_config(id_disp: str, prefijo: str = PREFIJO) -> str:
    return f"{prefijo}/device/{id_disp}/config"


def carga(id_disp: str, nombre: str = "Placa del libro",
          version: str = "1.0") -> dict:
    """Sensor de temperatura, relé, luz regulable y número (periodo)."""
    base = f"libro/{id_disp}"
    uid = f"libro_{id_disp}"
    return {
        "device": {"identifiers": [uid], "name": nombre,
                   "manufacturer": "Libro ESP32",
                   "model": "ESP32 + MQTT", "sw_version": version},
        "origin": {"name": "libro-esp32", "sw_version": version},
        "availability_topic": f"{base}/estado",
        "payload_available": "online",
        "payload_not_available": "offline",
        "qos": 1,
        "components": {
            "temp": {"platform": "sensor",
                     "unique_id": f"{uid}_temp",
                     "name": "Temperatura",
                     "device_class": "temperature",
                     "unit_of_measurement": "°C",
                     "state_topic": f"{base}/temperatura",
                     "value_template": "{{ value_json.temp }}"},
            "rele": {"platform": "switch",
                     "unique_id": f"{uid}_rele", "name": "Relé",
                     "command_topic": f"{base}/rele/set",
                     "state_topic": f"{base}/rele",
                     "payload_on": "ON", "payload_off": "OFF"},
            "luz": {"platform": "light",
                    "unique_id": f"{uid}_luz", "name": "Luz",
                    "command_topic": f"{base}/luz/set",
                    "state_topic": f"{base}/luz",
                    "brightness_command_topic": f"{base}/brillo/set",
                    "brightness_state_topic": f"{base}/brillo",
                    "brightness_scale": 255,
                    "payload_on": "ON", "payload_off": "OFF"},
            "periodo": {"platform": "number",
                        "unique_id": f"{uid}_periodo",
                        "name": "Periodo de medida",
                        "command_topic": f"{base}/periodo/set",
                        "state_topic": f"{base}/periodo",
                        "min": 1, "max": 3600, "step": 1,
                        "unit_of_measurement": "s"},
        },
    }


def comprobar(c: dict) -> list[str]:
    """Reglas de la documentación: devuelve la lista de fallos."""
    fallos = []
    if not c.get("device", {}).get("identifiers"):
        fallos.append("falta device.identifiers")
    if "origin" not in c:
        fallos.append("falta origin")
    uids = []
    for clave, comp in c.get("components", {}).items():
        if "platform" not in comp:
            fallos.append(f"{clave}: falta platform")
        if "unique_id" not in comp:
            fallos.append(f"{clave}: falta unique_id")
        uids.append(comp.get("unique_id"))
    if len(set(uids)) != len(uids):
        fallos.append("unique_id repetido")
    return fallos


if __name__ == "__main__":
    print(tema_config("a1b2c3"))
    print(json.dumps(carga("a1b2c3"), indent=1, ensure_ascii=False))
