"""Pruebas de las páginas web del capítulo 59 (repo/web).

1. La lógica JavaScript, con node --test (si hay node).
2. La sintaxis de cada .js, con node --check.
3. Cada página: sus archivos locales existen y MQTT.js va con la
   versión fijada y el mismo hash SRI en todas.
4. La PWA: manifiesto con lo que pide la instalación e iconos del
   tamaño que declara.
5. La página del 59c: data/ coincide con lo que da empaquetar.py.
6. Los UUID de Web Bluetooth coinciden con los de python/ble.
7. El panel real, con MQTT.js real, contra un Mosquitto local por
   WebSocket: recibe los retenidos y las medidas, cuenta los huecos
   y su orden al relé llega al broker con QoS 1 y sin retener.
"""
from __future__ import annotations

import json
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

import pytest
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from ble import gatt  # noqa: E402
from mqtt.broker_local import BrokerLocal, disponible  # noqa: E402
from web import empaquetar, mqttjs  # noqa: E402

WEB = Path(__file__).resolve().parents[2] / "web"
NODE = shutil.which("node")
sin_node = pytest.mark.skipif(not NODE, reason="node no instalado")


@sin_node
def test_logica_js_con_node_test():
    pruebas = sorted(str(p) for p in (WEB / "pruebas").glob("*.test.js"))
    pruebas += sorted(str(p) for p in (WEB.parent / "soluciones")
                      .glob("59-*/*.test.js"))     # las de soluciones
    r = subprocess.run([NODE, "--test", *pruebas], cwd=WEB,
                       capture_output=True, text=True, timeout=60)
    assert r.returncode == 0, r.stdout[-2000:] + r.stderr[-1000:]
    assert re.search(r"# fail 0", r.stdout)


@sin_node
def test_sintaxis_de_cada_js():
    for js in sorted(WEB.rglob("*.js")):
        r = subprocess.run([NODE, "--check", str(js)],
                           capture_output=True, text=True)
        assert r.returncode == 0, f"{js.name}: {r.stderr[-500:]}"


def test_paginas_enlazan_archivos_que_existen():
    htmls = sorted(WEB.rglob("*.html"))
    assert len(htmls) >= 5
    for h in htmls:
        for ref in empaquetar.referencias(h):
            assert ref.is_file(), f"{h.relative_to(WEB)} → {ref}"


def test_mqttjs_fijado_y_con_el_mismo_hash():
    for h in ("panel-mqtt/index.html", "pwa/index.html"):
        html = (WEB / h).read_text(encoding="utf-8")
        assert mqttjs.URL in html, h
        assert f'integrity="{mqttjs.SRI}"' in html, h
        assert 'crossorigin="anonymous"' in html, h
    sw = (WEB / "pwa" / "sw.js").read_text(encoding="utf-8")
    assert mqttjs.URL in sw


def test_manifiesto_de_la_pwa():
    m = json.loads((WEB / "pwa" / "manifest.webmanifest")
                   .read_text(encoding="utf-8"))
    for clave in ("name", "short_name", "start_url", "display",
                  "icons"):
        assert m.get(clave), clave
    assert m["display"] in ("standalone", "fullscreen", "minimal-ui")
    tamanos = set()
    for ic in m["icons"]:
        png = WEB / "pwa" / ic["src"]
        w, h = Image.open(png).size
        assert ic["sizes"] == f"{w}x{h}", ic["src"]
        tamanos.add(w)
    assert {192, 512} <= tamanos
    html = (WEB / "pwa" / "index.html").read_text(encoding="utf-8")
    assert 'rel="manifest"' in html


def test_data_del_59c_al_dia():
    assert empaquetar.al_dia() == [], \
        "ejecuta: python -m web.empaquetar"
    assert empaquetar.destino(WEB / "comun" / "x.js") == "comun/x.js"
    assert empaquetar.destino(WEB / "placa" / "a.js") == "a.js"


def test_uuid_de_web_bluetooth_iguales_que_python():
    js = (WEB / "bluetooth" / "gatt45b.js").read_text(encoding="utf-8")
    raiz = re.search(r'RAIZ = "([^"]+)"', js).group(1)
    usados = {c + raiz for c in re.findall(r'"(e0e5000\d)" \+ RAIZ',
                                           js)}
    assert usados == {gatt.SERVICIO_FABRICA, gatt.CAR_TEMP,
                      gatt.CAR_LED, gatt.CAR_RELE}


@sin_node
@pytest.mark.skipif(not disponible(), reason="sin Mosquitto")
def test_panel_contra_mosquitto_por_websocket():
    import paho.mqtt.client as mqtt
    js = mqttjs.ruta()
    if js is None:
        pytest.skip("MQTT.js no está en caché y no hay red")
    with BrokerLocal(websockets=True) as b:
        placa = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, "placa")
        ordenes = []
        placa.on_message = lambda c, u, m: ordenes.append(m)
        placa.connect("127.0.0.1", b.puerto)
        placa.subscribe("libro/+/rele/set", qos=1)
        placa.loop_start()
        # Retenidos antes de que llegue el panel: los debe ver igual.
        for tema, carga in (("estado", "online"), ("rele", "OFF"),
                            ("info", '{"version":"1.2"}')):
            placa.publish(f"libro/a1b2c3/{tema}", carga, qos=1,
                          retain=True).wait_for_publish()
        panel = subprocess.Popen(
            [NODE, "pruebas/panel_broker.js", str(js),
             f"ws://127.0.0.1:{b.puerto_ws}"], cwd=WEB,
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        assert panel.stdout.readline().strip() == "LISTO"
        for n in (1, 2, 4):            # falta la 3: un hueco
            placa.publish("libro/a1b2c3/temperatura",
                          json.dumps({"temp": 20 + n, "n": n}), qos=1)
        salida, error = panel.communicate(timeout=10)
        assert panel.returncode == 0, error
        estado = json.loads(salida.strip().splitlines()[-1])
        assert estado["estado"] == "online" and estado["rele"] is False
        assert estado["info"] == {"version": "1.2"}
        assert estado["temp"] == 24 and estado["perdidos"] == 1
        assert estado["muestras"] == 3
        fin = time.monotonic() + 3
        while not ordenes and time.monotonic() < fin:
            time.sleep(0.05)
        placa.loop_stop()
        assert ordenes, "la orden del panel no llegó"
        m = ordenes[0]
        assert m.topic == "libro/a1b2c3/rele/set"
        assert m.payload == b"ON" and m.qos == 1 and not m.retain
