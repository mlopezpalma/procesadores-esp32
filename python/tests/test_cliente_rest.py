"""Pruebas del cliente REST (capítulo 41) contra el ESP32 simulado
con http.server, en 127.0.0.1 y un puerto libre.
"""
from __future__ import annotations

import sys
import threading
from pathlib import Path

import pytest
import requests

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "rest"))

from cliente_rest import ClienteEsp32  # noqa: E402
from esp32_simulado_http import crear_servidor  # noqa: E402


@pytest.fixture
def servidor(tmp_path):
    fw = tmp_path / "firmware.bin"
    fw.write_bytes(b"\xe9" + b"\0" * 1023)     # 0xE9: cabecera de imagen
    s = crear_servidor(0, fw, "1.0.1")
    h = threading.Thread(target=s.serve_forever, daemon=True)
    h.start()
    yield s
    s.shutdown()
    s.server_close()


def base(s) -> str:
    return f"http://127.0.0.1:{s.server_address[1]}"


def test_estado_y_led(servidor):
    c = ClienteEsp32(base(servidor))
    e = c.estado()
    assert set(e) >= {"placa", "uptime_s", "rssi", "led", "temperatura"}
    assert e["led"] is False
    assert c.led(True) is True
    assert c.estado()["led"] is True
    assert c.led(False) is False


def test_led_mal_formado(servidor):
    r = requests.post(f"{base(servidor)}/api/led",
                      json={"encendido": "si"}, timeout=3)
    assert r.status_code == 400


def test_medidas_como_el_41a(servidor):
    url = f"{base(servidor)}/api/medidas"
    r = requests.post(url, json={"placa": "placa", "temperatura": 21.5,
                                 "humedad": 60}, timeout=3)
    assert r.status_code == 201 and r.json() == {"ok": True, "n": 1}
    assert ClienteEsp32(base(servidor)).medidas()[0]["temperatura"] == 21.5


def test_ota(servidor):
    v = requests.get(f"{base(servidor)}/ota/version.json", timeout=3).json()
    assert v["version"] == "1.0.1"
    fw = requests.get(v["url"], timeout=3)
    assert fw.status_code == 200 and fw.content[0] == 0xE9
    assert len(fw.content) == 1024


def test_ruta_inexistente(servidor):
    with pytest.raises(requests.HTTPError):
        ClienteEsp32(base(servidor), reintentos=0)._json(
            requests.get(f"{base(servidor)}/nada", timeout=3))


def test_placa_apagada():
    c = ClienteEsp32("http://127.0.0.1:9", plazo=0.5, reintentos=0)
    with pytest.raises(requests.ConnectionError):
        c.estado()
