"""Coherencia entre el firmware, Python y la página web (cap. 45-46).

Los UUID del servicio propio se escriben en cuatro sitios: los
main.cpp de 45b, 45c, 46j y 46k, python/ble/gatt.py y
web/ble/index.html. Si alguien cambia uno y olvida otro, el móvil ve
el servicio pero el PC o el navegador no lo encuentran. Esta prueba
lo detecta sin placa.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from ble import gatt  # noqa: E402

REPO = Path(__file__).resolve().parents[2]
RE_UUID = re.compile(r"e0e5[0-9a-f]{4}-3478-44b5-bdd8-4504c75dd66f")


def uuids(ruta: Path) -> set[str]:
    return set(RE_UUID.findall(ruta.read_text(encoding="utf-8")))


def test_firmware_y_python_coinciden():
    py = {gatt.SERVICIO_FABRICA, gatt.CAR_TEMP, gatt.CAR_LED,
          gatt.CAR_RELE, gatt.CAR_CAUDAL, gatt.CAR_MUESTRAS}
    for p in ("45b-periferico-sensor", "45c-central", "46j-caudal",
              "46k-dos-nucleos"):
        f = uuids(REPO / "proyectos" / p / "src" / "main.cpp")
        assert f and f <= py, p


def test_web_usa_los_uuid_de_45b():
    html = (REPO / "web" / "ble" / "index.html").read_text("utf-8")
    raiz = re.search(r'RAIZ = "([^"]+)"', html).group(1)
    for corto in re.findall(r'"(e0e5000\d)" \+ RAIZ', html):
        assert corto + raiz in {gatt.SERVICIO_FABRICA, gatt.CAR_TEMP,
                                gatt.CAR_LED, gatt.CAR_RELE}
    assert "requestDevice" in html and "startNotifications" in html
