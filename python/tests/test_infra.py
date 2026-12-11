"""Pruebas de la infraestructura de los capítulos 60 y 61 (repo/infra).

Sin arrancar contenedores comprueban:
1. Los Compose: imágenes con versión fija (nunca latest), reinicio
   automático, puertos sin repetir, secretos solo por variables de
   entorno y volúmenes declarados. Si hay Docker, además
   «docker compose config», que valida el archivo como lo haría al
   arrancar (sin descargar nada).
2. Mosquitto: los listeners del .conf son los puertos que publica
   Compose, y la configuración arranca en un Mosquitto local.
3. Telegraf: lee los temas que publican las placas y sus usuarios
   existen en la ACL.
4. Grafana: fuentes, paneles JSON y alertas coherentes entre sí.
5. La rotación de copias de seguridad.
"""
from __future__ import annotations

import json
import re
import shutil
import subprocess
import sys
from datetime import datetime, timedelta
from pathlib import Path

import pytest
import yaml

try:
    import tomllib
except ModuleNotFoundError:                  # Python < 3.11
    import tomli as tomllib

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from infra.rotacion import conservar  # noqa: E402
from mqtt.broker_local import disponible, esperar_puerto, \
    puerto_libre  # noqa: E402

INFRA = Path(__file__).resolve().parents[2] / "infra"
BASE, SERIES = INFRA / "base", INFRA / "series"
GRAFANA = SERIES / "grafana"
VERSIONES = {"eclipse-mosquitto": "2.1.4-alpine", "influxdb": "2.10.1",
             "telegraf": "1.40.4", "grafana/grafana": "13.3.2"}
SECRETO = re.compile(r"TOKEN|CLAVE|PASSWORD|SECRET", re.I)


def compose(ruta: Path) -> dict:
    return yaml.safe_load(ruta.read_text(encoding="utf-8"))


def servicios() -> dict:
    s = dict(compose(BASE / "compose.yaml")["services"])
    s.update(compose(SERIES / "compose.yaml")["services"])
    return s


# --- 1. Compose --------------------------------------------------------
def test_series_incluye_la_base():
    c = compose(SERIES / "compose.yaml")
    assert c["include"] == ["../base/compose.yaml"]
    assert c["name"] == compose(BASE / "compose.yaml")["name"]


@pytest.mark.parametrize("nombre", ["mosquitto", "influxdb",
                                    "telegraf", "grafana"])
def test_imagen_fija_y_reinicio(nombre):
    s = servicios()[nombre]
    imagen, _, etiqueta = s["image"].partition(":")
    assert etiqueta == VERSIONES[imagen], s["image"]
    assert s["restart"] == "unless-stopped"


def test_puertos_publicados_sin_repetir():
    vistos = {}
    for nombre, s in servicios().items():
        for p in s.get("ports", []):
            anfitrion, contenedor = str(p).split(":")
            assert anfitrion not in vistos, (nombre, vistos[anfitrion])
            vistos[anfitrion] = nombre
    assert vistos == {"1883": "mosquitto", "9001": "mosquitto",
                      "8086": "influxdb", "3000": "grafana"}


def test_secretos_solo_por_variables():
    for nombre, s in servicios().items():
        for k, v in (s.get("environment") or {}).items():
            if SECRETO.search(k):
                assert re.fullmatch(r"\$\{\w+\}", str(v)), (nombre, k)
    env = (SERIES / ".env.ejemplo").read_text(encoding="utf-8")
    usadas = set(re.findall(r"\$\{(\w+)\}",
                            (SERIES / "compose.yaml").read_text()))
    definidas = set(re.findall(r"^(\w+)=", env, re.M))
    assert usadas <= definidas, usadas - definidas
    assert ".env" in (SERIES / ".gitignore").read_text().split()


def test_volumenes_con_nombre_declarados():
    for ruta in (BASE, SERIES):
        c = compose(ruta / "compose.yaml")
        for s in c["services"].values():
            for v in s.get("volumes", []):
                origen = v.split(":")[0]
                if not origen.startswith("."):
                    assert origen in c["volumes"], (ruta.name, origen)
                else:
                    assert (ruta / origen).exists() or \
                        "guardadas" in origen, origen


@pytest.mark.skipif(not shutil.which("docker"), reason="sin docker")
def test_docker_compose_config(tmp_path):
    env = tmp_path / ".env"
    shutil.copy(SERIES / ".env.ejemplo", env)
    for ruta in (BASE, SERIES):
        r = subprocess.run(["docker", "compose", "--env-file",
                            str(env), "-f", str(ruta / "compose.yaml"),
                            "config", "-q"], capture_output=True,
                           text=True, timeout=60)
        if "permission denied" in r.stderr.lower():
            pytest.skip("sin permiso para hablar con Docker")
        assert r.returncode == 0, r.stderr


# --- 2. Mosquitto ------------------------------------------------------
def conf_mosquitto() -> str:
    return (BASE / "mosquitto" / "config" / "mosquitto.conf") \
        .read_text(encoding="utf-8")


def test_listeners_igual_que_los_puertos():
    listeners = re.findall(r"^listener (\d+)", conf_mosquitto(), re.M)
    publicados = [p.split(":")[1]
                  for p in servicios()["mosquitto"]["ports"]]
    assert listeners == publicados
    assert "allow_anonymous false" in conf_mosquitto()


@pytest.mark.skipif(not disponible(), reason="sin Mosquitto")
def test_la_configuracion_arranca(tmp_path):
    """El mismo .conf, con las rutas del contenedor llevadas a una
    carpeta temporal y otros puertos, en el Mosquitto del PC."""
    from mqtt.broker_local import MOSQUITTO, PASSWD
    p1, p2 = puerto_libre(), puerto_libre()
    conf = conf_mosquitto().replace("/mosquitto/", f"{tmp_path}/")
    conf = conf.replace("listener 1883", f"listener {p1} 127.0.0.1")
    conf = conf.replace("listener 9001", f"listener {p2} 127.0.0.1")
    (tmp_path / "config").mkdir()
    (tmp_path / "data").mkdir()
    (tmp_path / "log").mkdir()
    shutil.copy(BASE / "mosquitto" / "config" / "acl",
                tmp_path / "config" / "acl")
    pw = tmp_path / "config" / "passwd"
    subprocess.run([PASSWD, "-c", "-b", str(pw), "panel", "x"],
                   check=True, capture_output=True)
    (tmp_path / "m.conf").write_text(conf)
    proc = subprocess.Popen([MOSQUITTO, "-c", str(tmp_path / "m.conf")],
                            stdout=subprocess.PIPE,
                            stderr=subprocess.STDOUT)
    try:
        esperar_puerto(p1)
        esperar_puerto(p2)
    finally:
        proc.terminate()
        proc.wait(3)


def test_acl_tiene_los_usuarios_de_los_servicios():
    acl = (BASE / "mosquitto" / "config" / "acl").read_text()
    usuarios = set(re.findall(r"^user (\w+)", acl, re.M))
    assert {"panel", "movil", "telegraf"} <= usuarios
    assert "pattern write libro/%u/#" in acl


# --- 3. Telegraf -------------------------------------------------------
def telegraf() -> dict:
    return tomllib.loads((SERIES / "telegraf" / "telegraf.conf")
                         .read_text(encoding="utf-8"))


def test_telegraf_lee_lo_que_publican_las_placas():
    t = telegraf()
    m = t["inputs"]["mqtt_consumer"][0]
    assert m["servers"] == ["tcp://mosquitto:1883"]
    assert m["topics"] == ["libro/+/temperatura"]
    assert m["persistent_session"] and m["client_id"] and m["qos"] >= 1
    assert m["password"] == "${MQTT_CLAVE}"
    tp = m["topic_parsing"][0]
    assert tp["topic"] == m["topics"][0]
    assert tp["tags"].split("/").index("placa") == 1  # libro/<placa>
    main59b = (INFRA.parent / "proyectos" / "59b-placa-mqtt" / "src"
               / "main.cpp").read_text(encoding="utf-8")
    assert 'tema("temperatura")' in main59b


def test_telegraf_escribe_con_su_token():
    o = telegraf()["outputs"]["influxdb_v2"][0]
    assert o["token"] == "${INFLUX_TOKEN}"
    assert o["urls"] == ["http://influxdb:8086"]
    prep = (SERIES / "preparar_influx.sh").read_text()
    assert f"-o {o['organization']} -b {o['bucket']}" in prep


# --- 4. Grafana --------------------------------------------------------
def fuente() -> dict:
    d = yaml.safe_load((GRAFANA / "provisioning" / "datasources" /
                        "influxdb.yaml").read_text())
    return d["datasources"][0]


def tableros() -> list[dict]:
    return [json.loads(p.read_text(encoding="utf-8"))
            for p in sorted((GRAFANA / "paneles").glob("*.json"))]


def test_fuente_de_datos_flux_sin_secretos():
    f = fuente()
    assert f["jsonData"]["version"] == "Flux"
    assert f["secureJsonData"]["token"] == "${INFLUX_TOKEN_GRAFANA}"
    assert f["url"] == "http://influxdb:8086"


def test_proveedor_apunta_a_la_carpeta_montada():
    p = yaml.safe_load((GRAFANA / "provisioning" / "dashboards" /
                        "libro.yaml").read_text())["providers"][0]
    montajes = servicios()["grafana"]["volumes"]
    assert f"./grafana/paneles:{p['options']['path']}:ro" in montajes


def test_paneles_coherentes():
    uid = fuente()["uid"]
    tipos = set()
    for t in tableros():
        ids = [p["id"] for p in t["panels"]]
        assert len(ids) == len(set(ids)), "id de panel repetido"
        ocupado = set()
        for p in t["panels"]:
            g = p["gridPos"]
            assert g["x"] + g["w"] <= 24, p["title"]
            celdas = {(x, y) for x in range(g["x"], g["x"] + g["w"])
                      for y in range(g["y"], g["y"] + g["h"])}
            assert not celdas & ocupado, f"se solapa: {p['title']}"
            ocupado |= celdas
            assert p["datasource"]["uid"] == uid
            tipos.add(p["type"])
            for q in p["targets"]:
                assert 'from(bucket: "libro")' in q["query"]
                assert "range(start:" in q["query"]
                assert "${placa:json}" in q["query"]
        variables = [v["name"] for v in t["templating"]["list"]]
        assert variables == ["placa"]
    assert {"timeseries", "gauge", "stat", "table",
            "heatmap"} <= tipos


def test_las_medidas_de_los_paneles_existen():
    """ambiente la escribe el 61a; temperatura, Telegraf."""
    main = (INFRA.parent / "proyectos" / "61a-influx-por-lotes" /
            "src" / "main.cpp").read_text(encoding="utf-8")
    escritas = set(re.findall(r'l\.medida\("(\w+)"\)', main))
    escritas.add("temperatura")
    for t in tableros():
        for p in t["panels"]:
            for q in p["targets"]:
                for m in re.findall(r'_measurement == "(\w+)"',
                                    q["query"]):
                    assert m in escritas, (p["title"], m)


def test_alertas_bien_encadenadas():
    reglas = yaml.safe_load((GRAFANA / "provisioning" / "alerting" /
                             "reglas.yaml").read_text())
    uid = fuente()["uid"]
    for g in reglas["groups"]:
        for r in g["rules"]:
            refs = [d["refId"] for d in r["data"]]
            assert len(refs) == len(set(refs))
            assert r["condition"] in refs, r["title"]
            for d in r["data"]:
                assert d["datasourceUid"] in (uid, "__expr__")
                if d["datasourceUid"] == "__expr__":
                    assert d["model"]["expression"] in refs
            assert r["noDataState"] in ("OK", "NoData", "Alerting")
    cont = (GRAFANA / "provisioning" / "alerting" /
            "contactos.yaml").read_text()
    assert "${TELEGRAM_TOKEN}" in cont and "${CORREO_AVISOS}" in cont


# --- 5. Rotación de copias ---------------------------------------------
def nombres(dias: int, tipo="grafana"):
    t0 = datetime(2026, 12, 3, 3, 0)
    return [f"{tipo}-{(t0 - timedelta(days=d)):%Y%m%d-%H%M}.tgz"
            for d in range(dias)]


def test_rotacion_guarda_7_4_6():
    todos = nombres(400)                       # una copia al día
    q = conservar(todos)
    assert all(n in q for n in todos[:7])      # la última semana
    assert len(q) <= 7 + 4 + 6 and len(q) >= 13
    assert todos[-1] not in q                  # hace 400 días: fuera


def test_rotacion_por_tipo_y_respeta_lo_desconocido():
    todos = nombres(30) + nombres(30, "mosquitto") + ["LEEME.txt"]
    q = conservar(todos)
    assert "LEEME.txt" in q
    assert sum(n.startswith("mosquitto") for n in q) == \
        sum(n.startswith("grafana") for n in q)


def test_rotacion_casos_limite():
    assert conservar([]) == set()
    uno = nombres(1)
    assert conservar(uno) == set(uno)
    # dos copias el mismo día: solo la más reciente
    mismo = ["influx-20261203-0100", "influx-20261203-2300"]
    assert conservar(mismo) == {"influx-20261203-2300"}


def test_telegraf_sin_etiqueta_topic():
    """Sin topic_tag = "", Telegraf añade la etiqueta «topic» con el
    tema entero: una serie más por placa (visto en InfluxDB real)."""
    assert telegraf()["inputs"]["mqtt_consumer"][0]["topic_tag"] == ""


def test_solucion_60_7_opciones(tmp_path):
    """La solución del ejercicio 60.7: número de copias por opción."""
    sys.path.insert(0, str(INFRA.parent / "soluciones" /
                           "60-e7-rotacion"))
    import rotacion_cli
    for n in nombres(20):
        (tmp_path / n).write_text("x")
    sobran = rotacion_cli.main([str(tmp_path), "--dias", "14",
                                "--semanas", "0", "--meses", "0"])
    assert len(sobran) == 6
    sobran = rotacion_cli.main([str(tmp_path), "--dias", "3",
                                "--semanas", "0", "--meses", "0",
                                "--borrar"])
    assert len(list(tmp_path.iterdir())) == 3
    with pytest.raises(SystemExit):
        rotacion_cli.opciones([str(tmp_path), "--dias", "-1"])


def test_tarea_de_reduccion_coherente():
    """La tarea escribe en el bucket que crea preparar_influx.sh."""
    tarea = (SERIES / "tareas" / "reducir.flux").read_text()
    prep = (SERIES / "preparar_influx.sh").read_text()
    destino = re.search(r'to\(bucket: "([\w-]+)"', tarea).group(1)
    assert f"bucket create -n {destino}" in prep
    assert 'from(bucket: "libro")' in tarea
    assert "range(start: -task.every)" in tarea
