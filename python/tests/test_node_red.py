"""Pruebas de los flujos de Node-RED del capítulo 63 (repo/node-red).

Sin arrancar Node-RED comprueban:
1. Estructura de cada flujo: ids únicos, cables a nodos que existen
   y en la misma pestaña, subflujos y nodos de configuración que
   existen, tipos que trae algún paquete de package.json y
   credenciales que son solo variables ${…}.
2. Coherencia con el resto del libro: temas MQTT del libro, la ACL
   de Mosquitto, la API HTTP que usa el 63a y el puerto UDP del 57b.
3. Las funciones: el campo func de cada nodo es su archivo de
   funciones/, y cada función se ejecuta con Node.js (si está) con
   mensajes de prueba, comparando con los módulos de Python del
   libro (tramas del 57a, Modbus del SDM120, descubrimiento de HA).
4. Los ajustes, el package.json y el Compose.
"""
from __future__ import annotations

import base64
import json
import os
import random
import re
import shutil
import struct
import subprocess
from pathlib import Path

import pytest
import yaml

from esp32pc import tramas
from mqtt import ha
from nodered import filtros
from nodered import flujos as F

REPO = Path(__file__).resolve().parents[2]
NR = REPO / "node-red"
INFRA = REPO / "infra" / "node-red"
ACL = REPO / "infra" / "base" / "mosquitto" / "config" / "acl"


def _node() -> str | None:
    """Node.js: del PATH o de nvm (el que usa el autor)."""
    n = shutil.which("node")
    if n:
        return n
    nvm = sorted(Path.home().glob(".nvm/versions/node/*/bin/node"))
    return str(nvm[-1]) if nvm else None


NODE = _node()
con_node = pytest.mark.skipif(NODE is None, reason="sin Node.js")


def todos() -> dict[str, list[dict]]:
    return {r.name: F.cargar(r) for r in F.flujos()}


def nodos_de_tipo(tipo: str):
    for nombre, nodos in todos().items():
        for n in nodos:
            if n["type"] == tipo:
                yield nombre, n


# --- 1. Estructura ----------------------------------------------------
def test_hay_cinco_flujos():
    assert [r.name for r in F.flujos()] == [
        "63-api-placas.json", "63-guardar-avisar.json",
        "63-home-assistant.json", "63-panel.json", "63-pasarelas.json"]


@pytest.mark.parametrize("ruta", F.flujos(), ids=lambda r: r.name)
def test_estructura(ruta):
    assert F.comprobar(F.cargar(ruta), ruta.name) == []


def test_config_compartida_igual_en_todos():
    nodos = F.unir()          # lanza ValueError si dos difieren
    ids = [n["id"] for n in nodos]
    assert len(ids) == len(set(ids))
    assert ids.count("broker-libro") == 1


def test_comprobar_detecta_los_fallos():
    malo = [{"id": "t", "type": "tab"},
            {"id": "a", "type": "inject", "z": "t", "wires": [["x"]]},
            {"id": "a", "type": "debug", "z": "t", "wires": []},
            {"id": "b", "type": "nodo-inventado", "z": "t"},
            {"id": "c", "type": "mqtt in", "z": "t", "broker": "no",
             "topic": "casa/salon", "wires": [[]]},
            {"id": "d", "type": "server",
             "credentials": {"access_token": "eyJhbGciOi..."}}]
    fallos = " | ".join(F.comprobar(malo, "malo"))
    for trozo in ("ids repetidos", "a → x no existe", "tipo sin paquete",
                  "c.broker → no", "tema ajeno", "no es una variable"):
        assert trozo in fallos, trozo


def test_tipos_de_paquetes_declarados():
    deps = json.loads((NR / "package.json").read_text())["dependencies"]
    usados = {n["type"] for ns in todos().values() for n in ns
              if not n["type"].startswith("subflow:")}
    for paquete, tipos in F.TIPOS.items():
        if usados & tipos and paquete != "node-red":
            assert paquete in deps, paquete


def test_dashboard_bien_enlazado():
    nodos = {n["id"]: n for n in F.unir()}
    for n in nodos.values():
        if n["type"].startswith("ui-") and "group" in n:
            g = nodos[n["group"]]
            assert g["type"] == "ui-group"
            p = nodos[g["page"]]
            assert p["type"] == "ui-page"
            assert nodos[p["ui"]]["type"] == "ui-base"
            assert nodos[p["theme"]]["type"] == "ui-theme"


def test_temas_comodin():
    assert F.tema_encaja("libro/+/temperatura", "libro/+/temperatura")
    assert F.tema_encaja("libro/a1b2c3/rele/set", "libro/+/rele/set")
    assert not F.tema_encaja("libro/+/rele", "libro/+/rele/set")
    assert not F.tema_encaja("casa/+/temperatura", "libro/+/temperatura")
    assert F.tema_del_libro("malla/+/+")


# --- 2. Coherencia con el resto del libro -------------------------------
def _acl_usuario(usuario: str) -> list[tuple[str, str]]:
    reglas, dentro = [], False
    for linea in ACL.read_text().splitlines():
        if linea.startswith("user "):
            dentro = linea.split()[1] == usuario
        elif linea.startswith("pattern "):
            dentro = False
        elif dentro and linea.startswith("topic "):
            _, modo, tema = linea.split()
            reglas.append((modo, tema))
    return reglas


def _acl_permite(usuario: str, modo: str, tema: str) -> bool:
    def casa(t, p):
        tp, pp = t.split("/"), p.split("/")
        for i, x in enumerate(pp):
            if x == "#":
                return True
            if i >= len(tp) or (x != "+" and x != tp[i]):
                return False
        return len(tp) == len(pp)
    return any(m in (modo, "readwrite") and casa(tema, p)
               for m, p in _acl_usuario(usuario))


def test_acl_de_nodered_cubre_lo_que_leen_los_flujos():
    for _, n in nodos_de_tipo("mqtt in"):
        assert _acl_permite("nodered", "read", n["topic"]), n["topic"]


def test_la_api_es_la_que_usa_el_63a():
    codigo = (REPO / "proyectos" / "63a-api-node-red" / "src" /
              "main.cpp").read_text()
    urls = {(n["method"], n["url"]) for _, n in nodos_de_tipo("http in")}
    assert ("post", "/api/medida") in urls
    assert ("get", "/api/orden/:placa") in urls
    assert '"/api/medida"' in codigo and '"/api/orden/"' in codigo
    assert '"Content-Type", "application/json"' in codigo


def test_el_udp_es_el_del_57b():
    codigo = (REPO / "proyectos" / "57b-telemetria-wifi" / "src" /
              "main.cpp").read_text()
    puerto = re.search(r"PUERTO_UDP = (\d+)", codigo).group(1)
    [(_, n)] = list(nodos_de_tipo("udp in"))
    assert n["port"] == puerto


def test_modbus_como_el_capitulo_54():
    [(_, c)] = list(nodos_de_tipo("modbus-client"))
    assert c["serialBaudrate"] == "2400"            # SDM120 de fábrica
    [(_, inj)] = [x for x in nodos_de_tipo("inject")
                  if x[1]["id"] == "cada-10s"]
    regs = json.loads(inj["payload"])
    codigo = (REPO / "proyectos" / "55d-modbus-mqtt" / "src" /
              "main.cpp").read_text()
    for clave, reg in regs.items():
        assert re.search(rf'"{clave}".*0x{reg:04X}', codigo), clave


def test_entidades_de_home_assistant_del_62():
    entidades = set()
    for _, n in nodos_de_tipo("server-state-changed"):
        entidades |= set(n["entities"]["entity"])
    for _, n in nodos_de_tipo("api-call-service"):
        entidades |= set(n["entityId"])
        assert re.fullmatch(r"[a-z_]+\.[a-z_]+", n["action"])
    for _, n in nodos_de_tipo("api-current-state"):
        entidades.add(n["entity_id"])
    assert entidades == {
        "binary_sensor.presencia_salon_presencia",
        "switch.reles_salon_luz", "switch.reles_salon_enchufe",
        "sensor.medidor_casa_potencia", "cover.reles_salon_persiana",
        "sensor.estacion_salon_dpv"}


# --- 3. Funciones -----------------------------------------------------
def test_func_igual_que_su_archivo():
    usados = set()
    for _, n in nodos_de_tipo("function"):
        js = F.funcion_de(n)
        assert js.exists(), js
        assert n["func"] == js.read_text(encoding="utf-8"), js.name
        usados.add(js.name)
    assert usados == {p.name for p in F.FUNCIONES.glob("*.js")}


def test_funciones_caben_en_un_listado():
    for js in F.FUNCIONES.glob("*.js"):
        largas = [i for i, l in enumerate(js.read_text().splitlines(), 1)
                  if len(l) > 72]
        assert not largas, (js.name, largas)


def ejecutar(nombre: str, mensajes: list, env: dict | None = None,
             carpeta: Path = F.FUNCIONES, **almacenes) -> dict:
    """Ejecuta <carpeta>/<nombre>.js con pruebas/ejecutar-funcion.js."""
    entrada = {"codigo": (carpeta / f"{nombre}.js").read_text(),
               "mensajes": mensajes, "env": env or {}, **almacenes}
    r = subprocess.run([NODE, str(NR / "pruebas" / "ejecutar-funcion.js")],
                       input=json.dumps(entrada), capture_output=True,
                       text=True, timeout=30)
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


@con_node
def test_sintaxis_de_ajustes_y_arnes():
    for f in (NR / "settings.js", NR / "pruebas" / "ejecutar-funcion.js"):
        r = subprocess.run([NODE, "--check", str(f)], capture_output=True,
                           text=True)
        assert r.returncode == 0, r.stderr


@con_node
def test_extraer_placa():
    r = ejecutar("extraer-placa", [
        {"topic": "libro/a1b2c3/temperatura",
         "payload": {"temp": 21.5, "n": 3, "rssi": -60}},
        {"topic": "libro/a1b2c3/temperatura", "payload": "hola"},
        {"topic": "otra/cosa", "payload": {"temp": 1}}])
    bueno, malo, ajeno = r["salidas"]
    assert bueno["payload"] == 21.5 and bueno["topic"] == "a1b2c3"
    assert malo is None and ajeno is None
    assert len(r["avisos"]) == 1
    assert r["flujo"]["placas"]["a1b2c3"]["temp"] == 21.5


@con_node
def test_orden_rele_y_api_de_ordenes():
    env = {"PLACA": "a1b2c3"}
    r = ejecutar("orden-rele", [{"payload": True}, {"payload": "TOGGLE"},
                                {"payload": "TOGGLE"},
                                {"payload": False}], env)
    temas = {s["topic"] for s in r["salidas"]}
    assert temas == {"libro/a1b2c3/rele/set"}
    assert [s["payload"] for s in r["salidas"]] == \
        ["ON", "TOGGLE", "TOGGLE", "OFF"]
    assert r["global"]["ordenes"] == {"a1b2c3": "OFF"}
    assert _acl_permite("nodered", "write", "libro/a1b2c3/rele/set")
    # la placa pregunta: sin orden, 404; con orden, 200 y el texto
    peticion = {"req": {"params": {"placa": "a1b2c3"}}}
    sin = ejecutar("dar-orden", [peticion])["salidas"][0]
    con = ejecutar("dar-orden", [peticion],
                   **{"global": {"ordenes": {"a1b2c3": "ON"}}})
    assert sin["statusCode"] == 404
    assert con["salidas"][0]["statusCode"] == 200
    assert con["salidas"][0]["payload"] == "ON"
    mal = ejecutar("orden-rele", [{"payload": True}], {"PLACA": "XYZ"})
    assert mal["salidas"] == [None] and mal["errores"]


@con_node
def test_estado_rele_solo_de_su_placa():
    r = ejecutar("estado-rele", [{"topic": "libro/a1b2c3/rele",
                                  "payload": "ON"},
                                 {"topic": "libro/ffffff/rele",
                                  "payload": "ON"}],
                 {"PLACA": "a1b2c3"})
    assert r["salidas"][0]["payload"] is True
    assert r["salidas"][1] is None


@con_node
@pytest.mark.parametrize("cuerpo,codigo", [
    ({"placa": "a1b2c3", "temp": 21.5, "n": 17, "rssi": -61}, 204),
    ({"placa": "a1b2c3", "temp": 21.5, "n": 17}, 204),
    ({"placa": "A1B2C3", "temp": 21.5, "n": 17}, 400),
    ({"placa": "a1b2c3", "temp": 200, "n": 17}, 400),
    ({"placa": "a1b2c3", "temp": "21", "n": 17}, 400),
    ({"placa": "a1b2c3", "temp": 21.5, "n": 1.5}, 400),
    ("no soy JSON", 400)])
def test_validar_medida(cuerpo, codigo):
    [(resp, mqtt)] = ejecutar("validar-medida",
                              [{"payload": cuerpo}])["salidas"]
    assert resp["statusCode"] == codigo
    if codigo == 204:
        assert mqtt["topic"] == "libro/a1b2c3/temperatura"
        assert set(mqtt["payload"]) == {"temp", "n", "rssi"}
        assert F.tema_del_libro(mqtt["topic"])
        assert _acl_permite("nodered", "write", mqtt["topic"])
    else:
        assert mqtt is None and "error" in resp["payload"]


@con_node
def test_udp_descarta_desordenados():
    def dg(t):
        return {"payload": json.dumps({"id": "a1", "t_ms": t,
                                       "temp": 20.5, "led": 1})}
    r = ejecutar("udp-57b", [dg(1000), dg(2000), dg(1500), dg(2000),
                             dg(3000), {"payload": "{roto"}])
    pasan = [s is not None for s in r["salidas"]]
    assert pasan == [True, True, False, False, True, False]
    assert r["contexto"]["desordenados"] == 2
    assert r["salidas"][0]["payload"]["led"] is True


@con_node
def test_tramas_del_57a_igual_que_python():
    rnd = random.Random(63)
    medidas = [tramas.Medida(1000 * i, rnd.uniform(-10, 40),
                             bool(i % 2)) for i in range(20)]
    flujo = b"ESP-ROM:arranque\r\n"           # texto antes de las tramas
    for i, m in enumerate(medidas):
        flujo += tramas.trama(i, tramas.datos_medida(m))
        if i == 7:
            flujo += bytes([0x7E, 40, 1, 2])   # 0x7E falso
    trozos, i = [], 0
    while i < len(flujo):                      # como llegan por USB
        n = rnd.randint(1, 13)
        trozos.append(flujo[i:i + n])
        i += n
    r = ejecutar("trama-57a", [
        {"payload": {"__buffer": base64.b64encode(t).decode()}}
        for t in trozos])
    js = [m["payload"] for s in r["salidas"] for m in s[0]]
    py = [tramas.medida(datos)
          for _, datos in tramas.Desentramador().anadir(flujo)]
    assert len(js) == len(py) == 20
    for a, b in zip(js, py):
        assert a["t_ms"] == b.t_ms
        assert a["temp"] == pytest.approx(b.temp, abs=0.005)
        assert a["led"] == b.led


@con_node
@pytest.mark.parametrize("orden", ["ABCD", "CDAB"])
def test_float32(orden):
    valores = [230.5, 1.25, 0.0, -3.5e-3, 1234.5, 49.98]
    msgs = []
    for v in valores:
        alta, baja = struct.unpack(">HH", struct.pack(">f", v))
        msgs.append({"payload": [alta, baja] if orden == "ABCD"
                     else [baja, alta]})
    r = ejecutar("float32", msgs, {"ORDEN": orden})
    for s, v in zip(r["salidas"], valores):
        assert s["payload"] == pytest.approx(v, rel=1e-7)


@con_node
def test_peticion_sdm120():
    r = ejecutar("peticion-sdm120", [{"payload": 0x48,
                                      "parts": {"key": "energia"}}],
                 {"UNIDAD": "1"})
    p = r["salidas"][0]["payload"]
    assert p == {"fc": 4, "unitid": 1, "address": 72, "quantity": 2}
    assert r["salidas"][0]["parts"]["key"] == "energia"


@con_node
def test_estado_sdm120_y_descubrimiento():
    lectura = {"payload": {"tension": 230.5004, "corriente": 1.25,
                           "potencia": 276.0, "frecuencia": 50.0,
                           "energia": 1234.5}}
    r = ejecutar("estado-sdm120", [lectura, lectura],
                 {"MEDIDOR_ID": "sdm120_prueba"})
    (est, conf), (est2, conf2) = r["salidas"]
    assert est["topic"] == "libro/sdm120/sdm120_prueba/estado"
    assert est["payload"]["tension"] == 230.5
    assert conf["retain"] is True
    assert conf["topic"] == ha.tema_config("sdm120_prueba")
    assert ha.comprobar(conf["payload"]) == []
    assert conf2 is None and est2["payload"] == est["payload"]
    for t in (est["topic"], conf["topic"]):
        assert F.tema_del_libro(t) and _acl_permite("nodered", "write", t)


@con_node
def test_malla_a_home_assistant():
    tel = {"topic": "malla/!a1b2c3d4/TELEMETRY_APP",
           "payload": {"de": "!a1b2c3d4", "bateria_pct": 87}}
    txt = {"topic": "malla/!a1b2c3d4/TEXT_MESSAGE_APP",
           "payload": {"texto": "hola desde el monte"}}
    r = ejecutar("malla-a-ha", [tel, tel, txt,
                                {"topic": "malla/!a/POSITION_APP",
                                 "payload": {}}])
    (n1, m1), (n2, m2), (n3, m3), nada = r["salidas"]
    assert n1 is None and len(m1) == 2 and len(m2) == 1
    conf, estado = m1
    assert conf["retain"] is True
    assert ha.comprobar(conf["payload"]) == []
    assert conf["payload"]["device"]["identifiers"] == ["malla_a1b2c3d4"]
    assert estado == {"topic": "malla/!a1b2c3d4/bateria",
                      "payload": "87"}
    assert n3["payload"] == {"title": "Meshtastic !a1b2c3d4",
                             "message": "hola desde el monte"}
    assert nada is None
    for t in (conf["topic"], estado["topic"]):
        assert F.tema_del_libro(t) and _acl_permite("nodered", "write", t)


@con_node
def test_histeresis_igual_que_python():
    serie = [27.0, 29.0, 30.5, 29.9, 30.2, 28.5, 27.9, 28.1, 30.1, 31.0]
    msgs = [{"topic": "libro/a1b2c3/temperatura", "payload": {"temp": t}}
            for t in serie]
    r = ejecutar("umbral-histeresis", msgs, {"ALTO": "30", "BAJO": "28"})
    js = [(i, s["payload"].split()[0]) for i, s in enumerate(r["salidas"])
          if s is not None]
    py = filtros.histeresis(serie, 30, 28)
    assert [(i, "ALERTA" if k == "alerta" else "FIN") for i, k in py] == js
    malo = ejecutar("umbral-histeresis", msgs[:1], {"ALTO": "1",
                                                    "BAJO": "2"})
    assert malo["errores"]


@con_node
def test_guardar_influx_sqlite_y_telegram():
    m = {"topic": "libro/a1b2c3/temperatura",
         "payload": {"temp": 21.5, "n": 7, "rssi": -60}}
    p = ejecutar("a-influx", [m])["salidas"][0]["payload"]
    assert p["measurement"] == "temperatura"
    assert p["tags"] == {"placa": "a1b2c3"}
    assert p["fields"] == {"temp": 21.5, "n": 7, "rssi": -60}
    q = ejecutar("a-sqlite", [m])["salidas"][0]["params"]
    assert set(q) == {"$placa", "$t", "$temp", "$rssi"}
    t = ejecutar("a-telegram", [{"payload": "hola"}],
                 {"TELEGRAM_CHAT": "123"})["salidas"][0]["payload"]
    assert t == {"chatId": "123", "type": "message", "content": "hola"}
    vacio = ejecutar("a-telegram", [{"payload": "hola"}])
    assert vacio["salidas"] == [None] and vacio["avisos"]


def test_sentencias_sqlite_validas(tmp_path):
    import sqlite3
    sql = {n["id"]: n["sql"] for _, n in nodos_de_tipo("sqlite")}
    db = sqlite3.connect(tmp_path / "m.sqlite")
    db.executescript(sql["sqlite-crear"])
    db.execute(sql["sqlite-insertar"], {"placa": "a1b2c3", "t": 1,
                                        "temp": 21.5, "rssi": -60})
    assert db.execute("select count(*) from medidas").fetchone()[0] == 1


# --- Soluciones de los ejercicios ------------------------------------
SOL = NR / "soluciones"


@con_node
def test_solucion_5_api_placas():
    import time
    ahora = time.time() * 1000
    r = ejecutar("63-e5-api-placas", [{}], carpeta=SOL, flujo={
        "placas": {"b2": {"temp": 20.0, "rssi": -70, "t": ahora - 30000},
                   "a1": {"temp": 21.5, "rssi": -60, "t": ahora}}})
    lista = r["salidas"][0]["payload"]
    assert [p["placa"] for p in lista] == ["a1", "b2"]
    assert 29 <= lista[1]["hace_s"] <= 31


@con_node
def test_solucion_7_pzem_igual_que_el_mapa_del_54():
    from modbus import mapas
    valores = {"tension": 229.8, "corriente": 70.437, "potencia": 98.6,
               "energia": 15230, "frecuencia": 50.0,
               "factor_potencia": 0.98, "alarma": 0}
    regs = [0] * 10
    for reg in mapas.PZEM004T:
        regs[reg.direccion:reg.direccion + reg.n] = \
            mapas.a_registros(reg, valores[reg.nombre])
    p = ejecutar("63-e7-pzem", [{"payload": regs}],
                 carpeta=SOL)["salidas"][0]["payload"]
    for reg in mapas.PZEM004T:
        esperado = mapas.de_registros(
            reg, regs[reg.direccion:reg.direccion + reg.n])
        if reg.nombre == "energia":
            esperado /= 1000
        assert p[reg.nombre] == pytest.approx(esperado), reg.nombre
    assert regs[2] == 1             # 70 437 mA: la palabra alta cuenta


@con_node
def test_solucion_13_tres_estados():
    serie = [25, 31, 29.8, 35.5, 34.8, 33.9, 29.5, 28.9, 36]
    msgs = [{"topic": "libro/a1/temperatura", "payload": {"temp": x}}
            for x in serie]
    r = ejecutar("63-e13-tres-umbrales", msgs,
                 {"ALTO": "30", "MUY_ALTO": "35", "HISTERESIS": "1"},
                 carpeta=SOL)
    estados = [s["payload"].split("estado ")[1] if s else None
               for s in r["salidas"]]
    assert estados == [None, "alto", None, "muy alto", None, "alto",
                       None, "normal", "muy alto"]


def test_solucion_8_sql_media_horaria(tmp_path):
    import sqlite3
    sol = (REPO.parent / "soluciones" / "63.md").read_text()
    consulta = re.search(r"```consola\n(SELECT.*?;)\n```", sol,
                         re.S).group(1)
    sql = {n["id"]: n["sql"] for _, n in nodos_de_tipo("sqlite")}
    db = sqlite3.connect(tmp_path / "m.sqlite")
    db.executescript(sql["sqlite-crear"])
    ahora = 1796256000
    for i in range(360):                      # 1 h de una placa
        db.execute(sql["sqlite-insertar"], {"placa": "a1", "t": ahora -
                   3600 + i * 10, "temp": 20 + (i % 2), "rssi": -60})
    filas = db.execute(consulta.replace("strftime('%s', 'now')",
                                        str(ahora))).fetchall()
    assert sum(f[3] for f in filas) == 360
    assert all(f[0] == "a1" for f in filas)


# --- Filtros en Python ------------------------------------------------
def test_banda_muerta_casos_limite():
    assert filtros.banda_muerta([], 0.2) == []
    assert filtros.banda_muerta([5.0], 0.2) == [0]       # el 1.º pasa
    # banda 0: «deadbandEq» deja pasar hasta los repetidos (|d| = 0)
    assert filtros.banda_muerta([1.0, 1.0, 1.0], 0) == [0, 1, 2]
    assert filtros.banda_muerta([1.0, 1.0, 1.0], 0, igual=False) == [0]
    assert filtros.banda_muerta([0.0, 0.5, 1.0], 0.5) == [0, 1, 2]
    assert filtros.banda_muerta([0.0, 0.5, 1.0], 0.5, igual=False) == [0, 2]
    assert filtros.banda_muerta([0.0, 0.3, 0.6], 0.5) == [0, 2]


def test_histeresis_y_cruces():
    s = [29.9, 30.1, 29.9, 30.1, 29.9, 30.1]
    assert filtros.cruces_sin_histeresis(s, 30) == 3
    assert filtros.histeresis(s, 30, 28) == [(1, "alerta")]
    with pytest.raises(ValueError):
        filtros.histeresis(s, 28, 30)
    serie = filtros.serie_sintetica(horas=1)
    assert len(serie) == 360 and serie == filtros.serie_sintetica(horas=1)


# --- 4. Ajustes, paquetes y Compose -----------------------------------
def test_package_con_versiones_fijas():
    deps = json.loads((NR / "package.json").read_text())["dependencies"]
    for paquete, version in deps.items():
        assert re.fullmatch(r"\d+\.\d+\.\d+", version), paquete
    assert deps["@flowfuse/node-red-dashboard"] == "1.38.0"


def test_ajustes_sin_secretos():
    texto = (NR / "settings.js").read_text()
    assert "credentialSecret: process.env." in texto
    assert not re.search(r"(password|secret|token)\s*:\s*['\"]", texto,
                         re.I)


def test_compose_de_node_red():
    c = yaml.safe_load((INFRA / "compose.yaml").read_text())
    assert c["include"] == ["../base/compose.yaml"]
    s = c["services"]["nodered"]
    assert s["image"] == "nodered/node-red:5.0.10"
    assert s["restart"] == "unless-stopped"
    for v in s["volumes"]:
        origen = v.split(":")[0]
        if origen.startswith("."):
            assert (INFRA / origen).exists(), origen
        else:
            assert origen in c["volumes"]
    secreto = re.compile(r"TOKEN|CLAVE|HASH", re.I)
    for k, v in s["environment"].items():
        if secreto.search(k):
            assert re.fullmatch(r"\$\{\w+\}", str(v)), k
    usadas = set(re.findall(r"\$\{(\w+)\}",
                            (INFRA / "compose.yaml").read_text()))
    definidas = set(re.findall(r"^(\w+)=",
                               (INFRA / ".env.ejemplo").read_text(), re.M))
    assert usadas <= definidas, usadas - definidas
    assert ".env" in (INFRA / ".gitignore").read_text().split()
    # las variables que usan los flujos las da el Compose
    en_flujos = set(re.findall(r'"\$\{([A-Z0-9_]+)\}"',
                               json.dumps(F.unir())))
    assert en_flujos <= set(s["environment"]), \
        en_flujos - set(s["environment"])


@pytest.mark.skipif(not shutil.which("docker"), reason="sin docker")
def test_docker_compose_config(tmp_path):
    env = tmp_path / ".env"
    shutil.copy(INFRA / ".env.ejemplo", env)
    r = subprocess.run(["docker", "compose", "--env-file", str(env), "-f",
                        str(INFRA / "compose.yaml"), "config", "-q"],
                       capture_output=True, text=True, timeout=60,
                       env=dict(os.environ))
    if "permission denied" in r.stderr.lower():
        pytest.skip("sin permiso para hablar con Docker")
    assert r.returncode == 0, r.stderr
