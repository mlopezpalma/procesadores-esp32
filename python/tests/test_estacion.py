"""Capítulo 73 — La parte de PC de la estación meteorológica.

Prueba el modelo de energía, la carga MQTT y su paso a InfluxDB, el
descubrimiento de Home Assistant (y que coincide con el del
firmware), el paquete de Home Assistant, Telegraf y el panel de
Grafana. La última prueba hace el recorrido entero con un Mosquitto
local y la estación simulada.
"""
from __future__ import annotations

import json
import math
import re
import sys
import threading
from pathlib import Path

import pytest
import yaml

try:                                     # Python 3.11 o más
    import tomllib
except ImportError:                      # 3.10: la misma API
    import tomli as tomllib

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI.parent))
REPO = AQUI.parents[1]
NODO = REPO / "proyectos" / "73a-estacion-nodo"
INFRA = REPO / "infra" / "estacion"

from estacion import carga, descubrimiento  # noqa: E402
from estacion.presupuesto import (Ciclo, Fase, autonomia_h,  # noqa: E402
                                  periodo_minimo)
from ha import comprobar as C  # noqa: E402
from mqtt import broker_local  # noqa: E402
from mqtt.ha import comprobar as comprobar_ha  # noqa: E402
from series.protocolo_lineas import analizar  # noqa: E402


# --- Presupuesto de energía -------------------------------------------------
def test_ciclo_a_mano():
    # 1 s a 100 mA y 9 s dormido a 10 µA, más 1 µA continuo: 10 s
    c = Ciclo(10, [Fase("radio", 1, 100)], {"fondo": 1}, {"chip": 10})
    assert c.cargas() == pytest.approx({"radio": 100, "fondo": 0.01,
                                        "chip": 0.09})
    assert c.corriente_media_ma() == pytest.approx(10.01)


def test_autonomia_y_autodescarga():
    assert autonomia_h(1.0, 1000, 0.8) == pytest.approx(800)
    # 2 % de 1000 mAh al mes ≈ 27,8 µA más
    assert autonomia_h(1.0, 1000, 0.8, 0.02) == pytest.approx(
        800 / (1 + 20 / 720))
    with pytest.raises(ValueError):
        autonomia_h(0, 1000)


def test_periodo_minimo_es_la_inversa():
    fases = [Fase("a", 0.25, 30), Fase("w", 0.5, 100)]
    cont, sueno = {"div": 2.1}, {"chip": 5, "reg": 5}
    t = periodo_minimo(fases, cont, sueno, 0.3)
    assert Ciclo(t, fases, cont, sueno).corriente_media_ma() == \
        pytest.approx(0.3)
    with pytest.raises(ValueError):        # el fondo ya gasta más
        periodo_minimo(fases, {"scd": 450}, sueno, 0.3)


def test_periodo_que_no_deja_dormir():
    with pytest.raises(ValueError):
        Ciclo(1, [Fase("wifi", 1.5, 100)])


# --- Carga MQTT -----------------------------------------------------------------
EJEMPLO = {"t": 21.53, "hr": 48.2, "p": 1013.2, "co2": 612, "lux": 340,
           "vbat": 3.94, "rssi": -61, "n": 1234, "ms": 812}


def test_leer_carga_buena():
    m = carga.leer("libro/a1b2c3/meteo", json.dumps(EJEMPLO))
    assert m.placa == "a1b2c3" and m.descartados == []
    assert m.campos["co2"] == 612 and isinstance(m.campos["co2"], int)
    assert m.rocio() == pytest.approx(10.12, abs=0.01)


@pytest.mark.parametrize("tema", ["libro/a1b2c3/temperatura",
                                  "otra/a1b2c3/meteo", "libro/meteo"])
def test_temas_ajenos(tema):
    assert carga.leer(tema, json.dumps(EJEMPLO)) is None


def test_campos_malos_se_descartan():
    malo = dict(EJEMPLO, hr=130, co2=True, lux=None, x=1)
    m = carga.leer("libro/a/meteo", json.dumps(malo))
    assert set(m.descartados) == {"hr", "co2", "lux", "x"}
    assert m.rocio() is None                  # sin humedad no hay rocío
    assert carga.leer("libro/a/meteo", b"{no json") is None
    assert carga.leer("libro/a/meteo", "[1, 2]") is None


def test_linea_de_influx_ida_y_vuelta():
    m = carga.leer("libro/a1b2c3/meteo", json.dumps(EJEMPLO))
    ln = carga.a_linea(m, 1764766800000000000)
    p = analizar(ln)
    assert p.medida == "meteo" and p.etiquetas == {"placa": "a1b2c3"}
    assert p.campos["co2"] == 612 and p.campos["t"] == 21.53
    assert "rocio" in p.campos


# --- Descubrimiento de Home Assistant ----------------------------------------
def tabla_firmware() -> list[tuple]:
    texto = (NODO / "src" / "ha.cpp").read_text(encoding="utf-8")
    return re.findall(r'\{"(\w+)", "([^"]+)", "(\w+)", "([^"]+)"\}',
                      texto)


def test_firmware_y_python_anuncian_lo_mismo():
    assert tabla_firmware() == descubrimiento.SENSORES


def test_descubrimiento_valido_y_coherente():
    d = descubrimiento.carga("a1b2c3")
    assert comprobar_ha(d) == []
    periodo = int(re.search(r"PERIODO_S = (\d+)", (
        NODO / "include" / "config.h").read_text()).group(1))
    for clave, comp in d["components"].items():
        assert clave in carga.RANGOS           # la clave existe en el JSON
        assert comp["expire_after"] == 3 * periodo
        assert comp["state_topic"] == "libro/a1b2c3/meteo"


def test_paquete_de_home_assistant():
    paq = C.leer(INFRA / "homeassistant" / "estacion.yaml")
    conocidas = {descubrimiento.entidad(c) for c, *_ in
                 descubrimiento.SENSORES}
    conocidas |= {f"sensor.{C.slug(s['name'])}" for b in paq["template"]
                  for s in b["sensor"]}
    citadas = {e for e, _ in C.citadas(paq, "estacion.yaml")}
    assert citadas and citadas <= conocidas
    for a in paq["automation"]:
        assert all("trigger" in t and "platform" not in t
                   for t in a["triggers"])
        assert all("action" in x and "service" not in x
                   for x in a["actions"])


# --- Telegraf, Grafana y Compose ------------------------------------------------
def test_telegraf_lee_el_tema_de_la_estacion():
    cfg = tomllib.loads((INFRA / "telegraf.conf").read_text())
    entrada = cfg["inputs"]["mqtt_consumer"][0]
    assert entrada["topics"] == ["libro/+/meteo"]
    tp = entrada["topic_parsing"][0]
    partes = "libro/a1b2c3/meteo".split("/")
    med = [p for p, m in zip(partes, tp["measurement"].split("/"))
           if m == "measurement"]
    tag = [p for p, m in zip(partes, tp["tags"].split("/")) if m != "_"]
    assert med == ["meteo"] and tag == ["a1b2c3"]
    serie = tomllib.loads((REPO / "infra" / "series" / "telegraf" /
                           "telegraf.conf").read_text())
    assert entrada["client_id"] != \
        serie["inputs"]["mqtt_consumer"][0]["client_id"]


def test_panel_de_grafana():
    d = json.loads((INFRA / "grafana" / "estacion.json").read_text())
    fuente = yaml.safe_load((REPO / "infra" / "series" / "grafana" /
                             "provisioning" / "datasources" /
                             "influxdb.yaml").read_text())
    uid = fuente["datasources"][0]["uid"]
    for p in d["panels"]:
        q = p["targets"][0]["query"]
        campo = re.search(r'r._field == "(\w+)"', q).group(1)
        assert campo in carga.RANGOS
        assert 'r._measurement == "meteo"' in q
        assert p["datasource"]["uid"] == uid


def test_compose_reutiliza_las_series():
    c = yaml.safe_load((INFRA / "compose.yaml").read_text())
    s = yaml.safe_load((REPO / "infra" / "series" /
                        "compose.yaml").read_text())
    assert "../series/compose.yaml" in c["include"]
    assert c["services"]["telegraf-estacion"]["image"] == \
        s["services"]["telegraf"]["image"]


# --- De punta a punta, con Mosquitto ---------------------------------------------
@pytest.mark.skipif(not broker_local.disponible(),
                    reason="Mosquitto no está instalado")
def test_estacion_simulada_hasta_la_linea():
    import paho.mqtt.client as mqtt
    from estacion.simulada import EstacionSimulada
    with broker_local.BrokerLocal() as b:
        est = EstacionSimulada("127.0.0.1", b.puerto, placa="sim001")
        est.despertar()
        datos = est.despertar()
        est.cerrar()
        recibidos, listo = {}, threading.Event()

        def al_recibir(c, u, m):
            recibidos[m.topic] = m.payload
            if len(recibidos) == 2:
                listo.set()
        c = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
        c.on_message = al_recibir
        c.connect("127.0.0.1", b.puerto)
        c.subscribe([("libro/+/meteo", 1), ("homeassistant/#", 1)])
        c.loop_start()
        assert listo.wait(5)                   # los dos, retenidos
        c.loop_stop()
        c.disconnect()
    m = carga.leer("libro/sim001/meteo",
                   recibidos["libro/sim001/meteo"])
    assert m.campos["n"] == 2 and m.descartados == []
    assert m.campos["t"] == datos["t"]
    d = json.loads(recibidos[descubrimiento.tema_config("sim001")])
    assert comprobar_ha(d) == []
    assert math.isfinite(m.rocio())


# --- Solución del ejercicio 13 --------------------------------------------------
def test_solucion_e13_vigilancia():
    import importlib.util
    ruta = REPO / "soluciones" / "73-e13-vigilancia" / "vigilancia.py"
    spec = importlib.util.spec_from_file_location("vigilancia", ruta)
    v = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(v)
    normal = [(300 * k, {"n": k + 1, "ms": 800}) for k in range(288)]
    assert v.vigilar(normal) == []
    # reinicio en la 100, hueco de 20 min antes de la 200
    raro = [(t + (900 if i >= 200 else 0),
             {"n": c["n"] - (99 if i >= 100 else 0), "ms": c["ms"]})
            for i, (t, c) in enumerate(normal)]
    tipos = [a for _, a in v.vigilar(raro)]
    assert tipos == ["reinicio", "hueco"]
    # la última hora, a 1600 ms: la WiFi empeora
    lenta = normal[:-12] + [(t, dict(c, ms=1600)) for t, c in normal[-12:]]
    assert [a for _, a in v.vigilar(lenta)] == ["wifi"]
