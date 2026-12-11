"""MQTT.js 5.17.0 para las pruebas: lo descarga una vez y lo guarda.

Las páginas cargan MQTT.js desde unpkg con un hash SRI. Las pruebas
necesitan el mismo archivo en disco para ejecutarlo con node contra
un Mosquitto local. Este módulo lo busca en la caché del usuario y,
si no está, lo descarga y comprueba que su SHA-384 coincide con el
de las páginas. Sin red y sin caché devuelve None y la prueba se
salta.
"""
from __future__ import annotations

import base64
import hashlib
import os
import urllib.request
from pathlib import Path

VERSION = "5.17.0"
URL = f"https://unpkg.com/mqtt@{VERSION}/dist/mqtt.min.js"
SRI = ("sha384-lZUG9jmSBWAyKNozVczkWRUdfxVgKyhOKY1Do0G71s6q+DxHIsq"
       "+JAHZNGb9nFoO")
CACHE = Path(os.environ.get("XDG_CACHE_HOME",
                            Path.home() / ".cache")) / "libro-esp32"


def sri(datos: bytes) -> str:
    """Valor del atributo integrity: algoritmo y hash en base64."""
    return "sha384-" + base64.b64encode(
        hashlib.sha384(datos).digest()).decode()


def ruta(descargar: bool = True) -> Path | None:
    destino = CACHE / f"mqtt-{VERSION}.min.js"
    if destino.is_file() and sri(destino.read_bytes()) == SRI:
        return destino
    if not descargar:
        return None
    try:
        with urllib.request.urlopen(URL, timeout=15) as r:
            datos = r.read()
    except OSError:
        return None
    if sri(datos) != SRI:
        raise ValueError(f"{URL} no coincide con el hash fijado")
    destino.parent.mkdir(parents=True, exist_ok=True)
    destino.write_bytes(datos)
    return destino


if __name__ == "__main__":
    print(ruta() or "sin red y sin caché")
