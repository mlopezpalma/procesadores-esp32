"""Capítulo 62 — Pruebas de Home Assistant y ESPHome.

- La configuración de repo/homeassistant: entidades que existen,
  sintaxis actual de las automatizaciones, planos y plantillas.
- Los clientes REST y WebSocket contra el Home Assistant simulado.
- La placa 62a simulada, su cliente y el protocolo de la
  integración propia libro_placa.
- Las placas ESPHome: claves, GPIO frente a los esquemas, el
  componente propio en C++ frente a Python y, si está instalado,
  «esphome config» de verdad.
"""
import base64
import importlib.util
import json
import math
import os
import shutil
import subprocess
import threading
import time
from pathlib import Path

import pytest
import yaml

from ha import comprobar as C
from ha import psicrometria as P
from ha.placa import ClientePlaca
from ha.placa_simulada import PlacaSimulada
from ha.rest import ClienteREST, ErrorHA
from ha.servidor_simulado import HASimulado
from ha.ws import ClienteWS, ErrorWS

AQUI = Path(__file__).resolve().parent
REPO = AQUI.parents[1]
ESPHOME = REPO / "esphome"
TOKEN = "token-de-prueba"
CASA = {"switch.reles_salon_luz": "off",
        "cover.reles_salon_persiana": "open",
        "sensor.estacion_salon_temperatura": "21.5",
        "sensor.estacion_salon_dpv": "1.1",
        "binary_sensor.presencia_salon_presencia": "off"}


# ---------- configuración de Home Assistant ----------
def test_configuracion_del_libro_sin_fallos():
    assert C.fallos() == []


def test_todas_las_entidades_de_las_placas_aparecen():
    ent = C.entidades_esphome()
    for e in ("sensor.estacion_salon_temperatura", "sensor.estacion_salon_dpv",
              "cover.reles_salon_persiana", "switch.reles_salon_luz",
              "binary_sensor.presencia_salon_presencia",
              "sensor.medidor_casa_energia", "sensor.proxy_ble_senal_wifi"):
        assert e in ent
    # lo que la pantalla lee de Home Assistant no es suyo
    assert not any(k.startswith("sensor.pantalla_entrada_temp") for k in ent)


def test_slug_como_home_assistant():
    # comprobado contra Home Assistant 2026.12.0 real
    assert C.slug("Luz del salón con presencia, de noche") == \
        "luz_del_salon_con_presencia_de_noche"
    assert C.slug("Placa API señal") == "placa_api_senal"
    assert C.slug("Déficit  de   presión") == "deficit_de_presion"


@pytest.fixture
def ha_copia(tmp_path, monkeypatch):
    """Una copia de repo/homeassistant en la que estropear cosas."""
    copia = tmp_path / "homeassistant"
    shutil.copytree(C.HA, copia)
    monkeypatch.setattr(C, "HA", copia)
    return copia


def test_detecta_entidad_que_no_existe(ha_copia):
    f = ha_copia / "scripts.yaml"
    f.write_text(f.read_text().replace("switch.reles_salon_enchufe",
                                       "switch.reles_salon_enchufes"))
    assert C.fallos() == ["scripts.yaml: switch.reles_salon_enchufes no existe"]


def test_detecta_sintaxis_antigua(ha_copia):
    f = ha_copia / "automatizaciones.yaml"
    t = f.read_text().replace("    - trigger: sun", "    - platform: sun", 1)
    t = t.replace("    - action: cover.open_cover",
                  "    - service: cover.open_cover", 1)
    f.write_text(t)
    fallos = C.fallos_automatizaciones()
    assert any("sintaxis antigua" in x for x in fallos)
    assert any("service:" in x for x in fallos)


def test_detecta_entradas_del_plano(ha_copia):
    f = ha_copia / "automatizaciones.yaml"
    f.write_text(f.read_text().replace("      umbral: 1.6", "      umbra: 1.6"))
    fallos = C.fallos_automatizaciones()
    assert "DPV alto en el salón: entrada umbra que el plano no tiene" in fallos
    assert "DPV alto en el salón: falta la entrada umbral" in fallos


def test_ids_unicos_y_alias(ha_copia):
    f = ha_copia / "automatizaciones.yaml"
    f.write_text(f.read_text().replace("id: libro_persiana_por_la_manana",
                                       "id: libro_persiana_al_anochecer"))
    assert any("repetido" in x for x in C.fallos_automatizaciones())


def _plantilla_confort() -> str:
    cfg = C.leer(C.HA / "paquetes" / "plantillas.yaml")
    return cfg["template"][0]["sensor"][0]["state"]


@pytest.mark.parametrize("t, d, esperado", [
    ("21.5", "1.1", "bien"), ("18.2", "1.1", "frío"), ("27", "1.0", "calor"),
    ("23", "1.9", "seco"), ("22", "0.3", "húmedo"),
    ("unavailable", "1.0", "desconocido")])
def test_plantilla_de_confort(t, d, esperado):
    """Lo mismo que pegarla en Ajustes → Herramientas → Plantilla."""
    with HASimulado(TOKEN, {**CASA, "sensor.estacion_salon_temperatura": t,
                            "sensor.estacion_salon_dpv": d}) as ha:
        texto = ClienteREST(ha.url, TOKEN).plantilla(_plantilla_confort())
    assert texto == esperado


def test_dpv_de_ejemplo_supera_el_umbral_del_plano():
    auto = [a for a in C.leer(C.HA / "automatizaciones.yaml")
            if a["id"] == "libro_dpv_alto"][0]
    umbral = auto["use_blueprint"]["input"]["umbral"]
    assert P.deficit_kpa(25, 50) < umbral < P.deficit_kpa(30, 40)


# ---------- API REST y WebSocket contra el simulado ----------
@pytest.fixture
def ha():
    with HASimulado(TOKEN, CASA) as h:
        yield h


def test_rest_estado_accion_e_historial(ha):
    cli = ClienteREST(ha.url, TOKEN)
    assert cli.comprobar() == "API running."
    assert cli.estado("switch.reles_salon_luz")["state"] == "off"
    cambiados = cli.accion("switch", "toggle", entity_id="switch.reles_salon_luz")
    assert [e["state"] for e in cambiados] == ["on"]
    cli.accion("cover", "close_cover", entity_id=["cover.reles_salon_persiana"])
    assert cli.estado("cover.reles_salon_persiana")["state"] == "closed"
    from datetime import datetime, timedelta, timezone
    h = cli.historial("switch.reles_salon_luz",
                      datetime.now(timezone.utc) - timedelta(hours=1))
    assert [e["state"] for e in h] == ["off", "on"]


def test_rest_errores(ha):
    with pytest.raises(ErrorHA, match="401"):
        ClienteREST(ha.url, "token-malo").comprobar()
    cli = ClienteREST(ha.url, TOKEN)
    with pytest.raises(ErrorHA, match="404"):
        cli.estado("sensor.no_existe")
    with pytest.raises(ErrorHA, match="400"):
        cli.accion("switch", "romper", entity_id="switch.reles_salon_luz")
    with pytest.raises(ErrorHA, match="400"):
        cli.plantilla("{{ states('sensor.estacion_salon_temperatura') | float + }}")


def test_ws_autenticacion(ha):
    with pytest.raises(ErrorWS, match="Invalid access token"):
        ClienteWS(ha.url_ws, "token-malo")
    w = ClienteWS(ha.url_ws, TOKEN)
    assert w.version == "2026.12.0"
    assert w.ping() == "pong"
    assert {e["entity_id"] for e in w.estados()} == set(CASA)
    with pytest.raises(ErrorWS, match="unknown_command"):
        w.orden("no_existe")
    w.cerrar()


def test_ws_accion_y_avisos_de_cambio(ha):
    """Un cambio hecho por REST llega por el WebSocket al momento."""
    w = ClienteWS(ha.url_ws, TOKEN)
    cambios = w.cambios({"switch.reles_salon_luz"})
    rest = ClienteREST(ha.url, TOKEN)
    threading.Timer(0.1, rest.accion, ("switch", "turn_on"),
                    {"entity_id": "switch.reles_salon_luz"}).start()
    assert next(cambios) == ("switch.reles_salon_luz", "off", "on")
    w2 = ClienteWS(ha.url_ws, TOKEN)
    w2.accion("switch", "turn_off", "switch.reles_salon_luz")
    assert next(cambios) == ("switch.reles_salon_luz", "on", "off")
    w.cerrar(), w2.cerrar()


# ---------- la placa 62a y la integración propia ----------
def _protocolo():
    import sys
    sys.dont_write_bytecode = True    # sin __pycache__ en el componente
    ruta = (REPO / "homeassistant" / "custom_components" / "libro_placa"
            / "protocolo.py")
    spec = importlib.util.spec_from_file_location("protocolo_62", ruta)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_placa_rest():
    with PlacaSimulada("f1") as p:
        cli = ClientePlaca(p.host, "f1")
        assert cli.estado()["rele"] is False
        assert cli.rele("ON")["rele"] is True
        assert cli.rele("TOGGLE")["rele"] is False
        assert cli.rele("OFF")["cambios"] == 2       # OFF no cambia nada
        with pytest.raises(ValueError):
            cli.rele("ENCIENDE")
        import requests
        with pytest.raises(requests.HTTPError, match="401"):
            ClientePlaca(p.host, "otra").estado()
        r = requests.post(f"http://{p.host}/api/rele", data="{}",
                          headers=cli.cab, timeout=5)
        assert r.status_code == 400


def test_placa_avisa_por_websocket_al_pulsar():
    with PlacaSimulada("f1") as p:
        escucha = ClientePlaca(p.host, "f1").escuchar(tiempo=5)
        assert next(escucha)["rele"] is False        # estado al entrar
        t0 = time.perf_counter()
        threading.Timer(0.05, p.pulsar).start()
        assert next(escucha)["rele"] is True
        assert time.perf_counter() - t0 < 1
        escucha.close()


def test_placa_cierra_el_websocket_sin_ficha():
    from websockets.exceptions import ConnectionClosed
    from websockets.sync.client import connect
    with PlacaSimulada("f1") as p:
        with connect(f"ws://{p.host}/ws") as ws:
            ws.send(json.dumps({"tipo": "auth", "ficha": "otra"}))
            with pytest.raises(ConnectionClosed) as e:
                ws.recv(timeout=5)
            assert e.value.rcvd.code == 4001


def test_protocolo_de_la_integracion_coincide_con_la_placa():
    pr = _protocolo()
    assert json.loads(pr.mensaje_auth("f1")) == {"tipo": "auth", "ficha": "f1"}
    assert json.loads(pr.cuerpo_rele("TOGGLE")) == {"estado": "TOGGLE"}
    with pytest.raises(ValueError):
        pr.cuerpo_rele("on")
    with PlacaSimulada("f1") as p:
        e = pr.leer_estado(p.estado())
    assert e == {"temp": 41.5, "rele": False, "rssi": -58, "cambios": 0}
    for malo in ("no es json", "[1]", '{"tipo":"otro"}',
                 '{"tipo":"estado","temp":"40","rele":false}',
                 '{"tipo":"estado","temp":40,"rele":"no"}'):
        assert pr.leer_estado(malo) is None


def test_json_de_la_placa_simulada_igual_que_el_firmware():
    """El snprintf de 62a/src/main.cpp y el de la placa simulada."""
    fuente = (REPO / "proyectos" / "62a-api-propia" / "src" / "main.cpp"
              ).read_text(encoding="utf-8")
    for clave in ("tipo", "temp", "rele", "rssi", "cambios", "version"):
        assert f'\\"{clave}\\":' in fuente
    with PlacaSimulada("f1") as p:
        assert set(json.loads(p.estado())) == {
            "tipo", "temp", "rele", "rssi", "cambios", "version"}
        assert " " not in p.estado()


# ---------- las placas ESPHome ----------
def _placas():
    return [a for a in sorted(ESPHOME.glob("*.yaml"))
            if not a.name.startswith("secrets")]


def test_cada_placa_usa_la_base_y_su_clave():
    secretos = yaml.safe_load((ESPHOME / "secrets.ejemplo.yaml").read_text())
    vistas = set()
    for arch in _placas():
        cfg = C.leer(arch)
        assert str(cfg["packages"]["base"]) == "comun/base.yaml"
        clave = cfg["api"]["encryption"]["key"]
        assert clave.etiqueta == "!secret", arch.name
        assert str(clave) in secretos
        assert len(base64.b64decode(secretos[str(clave)])) == 32
        vistas.add(str(clave))
    assert len(vistas) == len(_placas())             # una clave por placa
    base = (ESPHOME / "comun" / "base.yaml").read_text()
    for s in __import__("re").findall(r"!secret (\w+)", base):
        assert s in secretos


def test_gpio_de_las_placas_iguales_que_los_esquemas():
    import re
    for carpeta in sorted((REPO / "proyectos").glob("62?-esphome-*")):
        con = carpeta / "conexiones.yaml"
        if not con.exists():
            continue
        cfg = yaml.safe_load(con.read_text())
        esq = {int(m) for p in sum(cfg["redes"].values(), [])
               for m in re.findall(r"ESP32\.GPIO(\d+)", p)}
        codigo = (carpeta / cfg["codigo"][0]).resolve().read_text()
        cod = {int(m) for m in re.findall(r"\bGPIO(\d+)\b", codigo)}
        assert esq == cod, carpeta.name


def test_compilacion_registrada_de_las_seis_placas():
    comp = json.loads((ESPHOME / "compilacion.json").read_text())
    assert comp["esphome"] == "2026.11.2"
    assert set(comp["resultados"]) == {a.stem for a in _placas()}
    for r in comp["resultados"].values():
        assert r["flash"][0] < r["flash"][1] and r["ram"][0] < r["ram"][1]


def test_psicrometria_casos_limite():
    assert P.presion_saturacion_kpa(0) == pytest.approx(0.61094)
    assert P.deficit_kpa(20, 100) == 0                 # aire saturado
    assert P.deficit_kpa(20, 0) == pytest.approx(P.presion_saturacion_kpa(20))
    assert math.isnan(P.deficit_kpa(20, 101))
    assert P.punto_rocio(20, 100) == pytest.approx(20)  # saturado: Td = T
    assert P.punto_rocio(25, 50) < 25


@pytest.mark.skipif(not shutil.which("g++"), reason="sin g++")
def test_componente_cpp_igual_que_python(tmp_path):
    exe = tmp_path / "arnes_dpv"
    subprocess.run(["g++", "-std=c++17", "-Wall", "-Werror", "-I",
                    str(ESPHOME / "componentes" / "deficit_vapor"),
                    str(AQUI / "arnes_dpv.cpp"), "-o", str(exe)], check=True)
    casos = [(25, 50), (15, 50), (30, 40), (-10, 80), (0, 100), (45, 5),
             (20, 101), (70, 50)]
    entrada = "\n".join(f"{t} {h}" for t, h in casos)
    salida = subprocess.run([str(exe)], input=entrada, text=True,
                            capture_output=True, check=True).stdout.split()
    for (t, h), s in zip(casos, salida):
        esperado = P.deficit_kpa(t, h)
        if math.isnan(esperado):
            assert s == "nan"
        else:
            assert float(s) == pytest.approx(esperado, abs=2e-5)


@pytest.mark.skipif(not (os.environ.get("ESPHOME") or shutil.which("esphome")),
                    reason="ESPHome no instalado (ESPHOME=ruta/al/esphome)")
def test_esphome_config_de_verdad(tmp_path):
    esphome = os.environ.get("ESPHOME") or shutil.which("esphome")
    env = dict(os.environ, PATH=f"{Path(esphome).parent}:{os.environ['PATH']}",
               TMPDIR=str(tmp_path))
    r = subprocess.run([str(ESPHOME / "validar.sh"), "config"], env=env,
                       capture_output=True, text=True, timeout=600)
    assert r.returncode == 0, r.stdout + r.stderr
    assert r.stdout.count("bien") == len(_placas())


def test_compose_de_home_assistant():
    c = yaml.safe_load((REPO / "infra" / "homeassistant" / "compose.yaml")
                       .read_text())
    s = c["services"]["homeassistant"]
    assert s["image"].endswith(":2026.12.0")          # versión fija
    assert s["network_mode"] == "host"
    assert s["stop_grace_period"] == "60s"
    assert "../../homeassistant:/config" in s["volumes"]
    assert c["include"] == ["../base/compose.yaml"]
    ign = (REPO / "homeassistant" / ".gitignore").read_text()
    for patron in ("secrets.yaml", ".storage/", "*.db"):
        assert patron in ign


# ---------- soluciones de los ejercicios con código ----------
SOL = REPO / "soluciones"


@pytest.mark.skipif(not shutil.which("g++"), reason="sin g++")
def test_e7_dpv_de_hoja(tmp_path):
    exe = tmp_path / "hoja"
    fuente = tmp_path / "hoja.cpp"
    fuente.write_text('#include <cstdio>\n#include "calculo.h"\nint main()'
                      '{std::printf("%.4f %.4f", deficit_vapor_calculo::'
                      'deficit_kpa(25, 50, 2), deficit_vapor_calculo::'
                      'deficit_kpa(25, 50));}')
    subprocess.run(["g++", "-std=c++17", "-Wall", "-Werror", "-I",
                    str(SOL / "62-e7-dpv-hoja"), str(fuente), "-o", str(exe)],
                   check=True)
    hoja, aire = map(float, subprocess.run([str(exe)], capture_output=True,
                                           text=True).stdout.split())
    e_aire = 0.5 * P.presion_saturacion_kpa(25)
    assert hoja == pytest.approx(P.presion_saturacion_kpa(23) - e_aire, abs=1e-3)
    assert aire == pytest.approx(P.deficit_kpa(25, 50), abs=1e-3)
    assert hoja < aire               # hoja más fría: menos déficit


def _modulo(ruta: Path, nombre: str):
    import sys
    sys.dont_write_bytecode = True    # sin __pycache__ en soluciones/
    spec = importlib.util.spec_from_file_location(nombre, ruta)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_e8_tiempo_con_presencia(ha):
    tp = _modulo(SOL / "62-e8-tiempo-presencia" / "tiempo_presencia.py", "tp")
    instantes = iter([0.0, 600.0, 900.0, 1500.0])     # reloj simulado
    w = ClienteWS(ha.url_ws, TOKEN)
    cambios = w.cambios({tp.PRESENCIA})
    rest = ClienteREST(ha.url, TOKEN)

    def mover():
        for v in ("on", "off", "on", "off"):
            ha.casa.poner(tp.PRESENCIA, v)
    threading.Timer(0.1, mover).start()
    total = tp.sumar(cambios, reloj=lambda: next(instantes), maximo=4)
    assert total == 600 + 600
    assert rest.estado(tp.PRESENCIA)["state"] == "off"
    w.cerrar()


@pytest.mark.parametrize("dpv, hum, esperado", [
    ("0.3", "50", "True"), ("1.0", "75", "True"), ("1.0", "50", "False")])
def test_e14_plantilla_ventilar(dpv, hum, esperado):
    cfg = C.leer(SOL / "62-e14-ventilar" / "plantillas.yaml")
    plantilla = cfg["template"][0]["binary_sensor"][0]["state"]
    with HASimulado(TOKEN, {"sensor.estacion_salon_dpv": dpv,
                            "sensor.estacion_salon_humedad": hum}) as h:
        assert ClienteREST(h.url, TOKEN).plantilla(plantilla) == esperado


def test_e5_y_e12_automatizaciones_con_sintaxis_actual():
    for ruta in (SOL / "62-e5-luz-por-lux" / "automatizacion.yaml",
                 SOL / "62-e12-invernadero" / "automatizacion.yaml"):
        for a in C.leer(ruta):
            assert all("trigger" in t and "platform" not in t
                       for t in a["triggers"])
            assert all("service" not in x for x in a["actions"])
