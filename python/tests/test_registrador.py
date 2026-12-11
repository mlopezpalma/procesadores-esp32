"""Pruebas del registrador con IA (capítulo 77).

1. evento.h, decision_nodo.h y pasarela.h, compilados con g++, dan
   los mismos bytes y el mismo JSON que sus espejos de Python.
2. La decisión del nodo: confirmación, vuelta a la normal, recuerdo,
   latidos, reintentos sin ACK y falsos positivos sueltos.
3. La pasarela: repetidos, perdidos, nodo reiniciado, silencio y
   tabla llena.
4. El presupuesto: un ciclo resuelto a mano y las tres estrategias
   de envío ordenadas como dice el capítulo.
5. Un día simulado de tres nodos: la avería se avisa una vez, los
   reenvíos no duplican y los mensajes pasan por Mosquitto.
6. Telegraf, Grafana y Compose casan con los temas y los campos, y el
   JSON de la pasarela se convierte en una línea de InfluxDB válida.
"""
from __future__ import annotations

import json
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

import numpy as np
import pytest
import yaml

try:
    import tomllib
except ImportError:          # Python 3.10
    import tomli as tomllib

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from mqtt.broker_local import BrokerLocal, disponible  # noqa: E402
from registrador import a_influx  # noqa: E402
from registrador import decision as D  # noqa: E402
from registrador import evento as E  # noqa: E402
from registrador import pasarela as PS  # noqa: E402
from registrador import presupuesto as PR  # noqa: E402
from registrador.simulado import simular  # noqa: E402
from series.protocolo_lineas import analizar  # noqa: E402

AQUI = Path(__file__).resolve().parent
REPO = AQUI.parents[1]
NODO = REPO / "proyectos" / "77a-registrador-nodo" / "src"
PASARELA = REPO / "proyectos" / "77b-registrador-pasarela" / "src"
INFRA = REPO / "infra" / "registrador"


@pytest.fixture(scope="module")
def arnes(tmp_path_factory):
    gpp = shutil.which("g++")
    if gpp is None:
        pytest.skip("no hay g++ en este PC")
    exe = tmp_path_factory.mktemp("arnes76") / "arnes_registrador"
    subprocess.run([gpp, "-O2", "-std=c++17", "-I", str(NODO), "-I",
                    str(PASARELA), str(AQUI / "arnes_registrador.cpp"),
                    "-o", str(exe)], check=True)
    return exe


def _correr(exe, modo, texto):
    r = subprocess.run([str(exe), modo], input=texto,
                       capture_output=True, text=True, check=True)
    return r.stdout.split("\n")[:-1]


def _medidas(n, semilla):
    """Medidas al azar con rachas de máquina mala y ACK perdidos."""
    rng = np.random.default_rng(semilla)
    mala, res = False, []
    for _ in range(n):
        if rng.random() < 0.03:
            mala = not mala
        f = int(rng.integers(2, 5)) if mala else \
            int(rng.random() < 0.08)
        m = D.Medida(4, f, int(rng.integers(0, f + 1)),
                     float(np.float32(rng.uniform(0, 5))),
                     float(np.float32(rng.uniform(0, 0.2))),
                     int(rng.integers(3300, 4200)),
                     int(rng.integers(900, 1300)))
        res.append((m, bool(rng.random() > 0.15)))
    return res


# ------------------------------------------------------- 1. C++ = Python
def test_evento_de_20_bytes():
    assert E.TAMANO == 20
    h = (NODO / "evento.h").read_text(encoding="utf-8")
    assert "sizeof(Evento) == 20" in h
    e = E.Evento(E.ANOMALIA, 3, 7, 1234, 182, 61, 3912, 1100)
    b = e.bytes()
    assert b[:4] == bytes([0x52, 1, 1, 3])
    assert int.from_bytes(b[4:8], "little") == 7
    assert E.leer(b) == e
    with pytest.raises(ValueError):
        E.leer(b[:-1])


def test_decision_cpp_igual_que_python(arnes):
    casos = _medidas(4000, 76)
    lineas, esperado = [], []
    e = D.EstadoNodo()
    for m, ack in casos:
        if D.despertar(e, m):
            esperado.append(e.ev.bytes().hex())
            D.confirmar(e, ack)
        else:
            esperado.append("-")
        lineas.append(f"{m.ventanas} {m.fuera_espectro} {m.fuera_nivel} "
                      f"{m.error_max} {m.rms_max} {m.bateria_mv} "
                      f"{m.activo_ms} {int(ack)}")
    cpp = _correr(arnes, "decision", "\n".join(lineas) + "\n")
    assert cpp == esperado
    clases = {int(x[4:6], 16) for x in esperado if x != "-"}
    assert clases == {E.LATIDO, E.ANOMALIA, E.NORMAL}


def test_pasarela_cpp_igual_que_python(arnes):
    rng = np.random.default_rng(7)
    t = PS.Tabla()
    macs = [bytes([0x24, 0x6F, 0x28, 0, 0, i]) for i in range(20)]
    sec = [0] * 20
    lineas, esperado, ahora = [], [], 0
    for _ in range(3000):
        ahora += int(rng.integers(0, 120_000))
        if rng.random() < 0.05:
            limite = int(rng.integers(60_000, 600_000))
            x = t.callado(ahora, limite)
            esperado.append(x.nombre if x else "-")
            lineas.append(f"c {ahora} {limite}")
            continue
        k = int(rng.integers(0, 20))
        r = rng.random()
        sec[k] += 0 if r < 0.1 else (int(rng.integers(2, 5))
                                     if r < 0.15 else 1)
        if rng.random() < 0.005:
            sec[k] = 1                       # el nodo se reinició
        d = E.Evento(int(rng.integers(0, 3)), int(rng.integers(0, 4)),
                     sec[k], int(rng.integers(0, 10**6)),
                     int(rng.integers(0, 600)), int(rng.integers(0, 300)),
                     3900, 1100).bytes()
        if rng.random() < 0.01:
            d = d[:-1]                       # trama ajena
        rssi = int(rng.integers(-90, -30))
        res, x = t.recibir(macs[k], d, ahora)
        j = PS.json_evento(d, rssi, x) if res == PS.NUEVO else ""
        esperado.append(f"{res} {j}")
        lineas.append(f"r {macs[k].hex()} {d.hex()} {ahora} {rssi + 256}")
    cpp = _correr(arnes, "pasarela", "\n".join(lineas) + "\n")
    assert cpp == esperado
    assert any(x.startswith(f"{PS.LLENA} ") for x in esperado)
    assert sum(n.perdidos for n in t.nodos) > 0


# ---------------------------------------------------------- 2. decisión
def _secuencia(fueras, acks=None, p=None):
    e, envios = D.EstadoNodo(), []
    for i, f in enumerate(fueras):
        m = D.Medida(4, f, 0, 2.0 if f else 0.5, 0.03)
        if D.despertar(e, m, p):
            envios.append((i, E.CLASES[e.ev.clase], e.ev.secuencia))
            D.confirmar(e, True if acks is None else acks[i])
    return envios


def test_confirma_y_vuelve_a_la_normal():
    f = [0] * 10 + [3] * 10 + [0] * 10
    assert _secuencia(f) == [(11, "anomalia", 1), (22, "normal", 2)]


def test_falso_positivo_suelto_no_avisa():
    f = [0, 0, 3, 0, 0, 3, 0, 3, 0, 0, 1, 1, 1, 0] * 3
    assert _secuencia(f) == []


def test_latido_y_recuerdo_cada_hora():
    envios = _secuencia([0] * 130)
    assert [i for i, c, _ in envios] == [59, 119]       # cada 60
    envios = _secuencia([0] + [4] * 150)
    assert [(i, c) for i, c, _ in envios] == [(2, "anomalia"),
                                              (62, "anomalia"),
                                              (122, "anomalia")]


def test_reintentos_sin_ack_y_misma_secuencia():
    f = [0] * 5 + [3] * 10
    acks = [True] * 6 + [False] * 2 + [True] * 7
    envios = _secuencia(f, acks)
    # sin ACK en 6 y 7: se reenvía en 7 y 8 con la misma secuencia
    assert envios == [(6, "anomalia", 1), (7, "anomalia", 1),
                      (8, "anomalia", 1)]
    acks = [True] * 6 + [False] * 9
    envios = _secuencia(f, acks)
    assert len(envios) == 3          # tres intentos fallidos y se rinde


# ---------------------------------------------------------- 3. pasarela
def test_repetidos_perdidos_reinicio_y_silencio():
    t, mac = PS.Tabla(), b"\x24\x6f\x28\x00\x00\x01"
    ev = lambda s: E.Evento(E.LATIDO, 0, s).bytes()  # noqa: E731
    assert t.recibir(mac, ev(5), 0)[0] == PS.NUEVO
    assert t.recibir(mac, ev(5), 10)[0] == PS.REPETIDO
    assert t.recibir(mac, ev(8), 20)[0] == PS.NUEVO
    x = t.nodos[0]
    assert (x.recibidos, x.repetidos, x.perdidos) == (2, 1, 2)
    assert t.recibir(mac, ev(1), 30)[0] == PS.NUEVO   # pila nueva
    assert t.callado(1000, 2000) is None
    assert t.callado(3000, 2000) is x
    assert t.callado(4000, 2000) is None             # se avisa una vez
    assert t.recibir(mac, b"\x00" * 20, 40)[0] == PS.MALO
    assert PS.tema(x, "evento") == "libro/registrador/246f28000001/evento"


# --------------------------------------------------------- 4. presupuesto
def test_ciclo_a_mano():
    h = PR.Hipotesis(i_cpu_ma=20, i_acel_ma=0, t_arranque_s=0.5,
                     t_muestreo_s=0.5, t_analisis_s=0, ua_sueno_chip=10,
                     ua_regulador=0, ua_sensor_dormido=0, ua_divisor=0)
    # 1 s a 20 mA = 20 mA·s; 59 s a 10 µA = 0,59 mA·s → 20,59/60 mA
    assert PR.corriente_media_ma(60, 0, h=h) == pytest.approx(
        20.59 / 60)
    # un envío al día de una trama de 20 B a 1 Mbit/s
    t_tx = (192 + (43 + 20) * 8) / 1e6
    q = 0.030 * 84 + t_tx * 335
    assert PR.carga_envio_mas(20, h) == pytest.approx(q)
    assert PR.corriente_media_ma(60, 1, h=h) == pytest.approx(
        20.59 / 60 + q / 86400)
    assert PR.envios_dia_eventos(60, 60, 2) == pytest.approx(28)


def test_eventos_ahorran_radio_y_bateria():
    bruto, bandas, eventos = PR.estrategias()
    assert bruto.bytes_dia == 1000 * 2 * 86400
    assert bruto.autonomia_dias < 1                # radio siempre oída
    assert bandas.tramas_dia == 1440 and eventos.tramas_dia == 28
    assert eventos.aire_s_dia < bandas.aire_s_dia / 50
    assert eventos.i_media_ma < bandas.i_media_ma < bruto.i_media_ma
    assert eventos.autonomia_dias > 2 * bruto.autonomia_dias


# ------------------------------------------------------ 5. día simulado
def test_dia_simulado():
    salida, radio, tabla = simular(horas=24, p_perdida=0.1)
    eventos = [json.loads(c) for t, c, _ in salida
               if t.endswith("/evento")]
    del_2 = [e for (t, _, _), e in zip(
        [s for s in salida if s[0].endswith("/evento")], eventos)
        if t.split("/")[2].endswith("03")]
    clases = [e["clase"] for e in del_2]
    assert clases.count("anomalia") >= 1 and clases.count("normal") == 1
    # ningún evento se publica dos veces
    for x in tabla.nodos:
        n = [e["n"] for (t, _, _), e in zip(
            [s for s in salida if s[0].endswith("/evento")], eventos)
            if x.nombre in t]
        assert len(n) == len(set(n))
    assert radio["sin_ack"] > 0
    assert sum(x.repetidos for x in tabla.nodos) > 0
    # tres nodos, un día: decenas de tramas, no 1440 por nodo
    assert radio["tramas"] < 3 * 40


@pytest.mark.skipif(not disponible(), reason="sin Mosquitto")
def test_dia_simulado_por_mosquitto():
    import paho.mqtt.client as mqtt
    salida, _, _ = simular(horas=6)
    with BrokerLocal() as b:
        llegan = []
        c = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, "panel")
        c.on_message = lambda c, u, m: llegan.append(
            (m.topic, m.payload.decode()))
        c.connect("127.0.0.1", b.puerto)
        c.subscribe("libro/registrador/#", 1)
        c.loop_start()
        time.sleep(0.3)
        p = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, "pasarela")
        p.connect("127.0.0.1", b.puerto)
        p.loop_start()
        for tema, carga, ret in salida:
            p.publish(tema, carga, 1, ret).wait_for_publish()
        fin = time.time() + 3
        while len(llegan) < len(salida) and time.time() < fin:
            time.sleep(0.05)
        p.loop_stop()
        c.loop_stop()
    assert [(t, cg) for t, cg, _ in salida] == llegan
    for t, cg in llegan:
        if t.endswith("/evento"):
            pt = analizar(a_influx.linea_de(t, cg, 1))
            assert pt.medida == "registrador"
            assert pt.campos["clase"] in ("latido", "anomalia", "normal")


# --------------------------------------------- 6. Telegraf, Grafana, Compose
def test_telegraf_lee_los_eventos():
    cfg = tomllib.loads((INFRA / "telegraf.conf").read_text())
    ent = cfg["inputs"]["mqtt_consumer"][0]
    assert ent["topics"] == [a_influx.TEMA]
    assert ent["json_string_fields"] == ["clase"]
    tp = ent["topic_parsing"][0]
    partes = "libro/registrador/246f28000001/evento".split("/")
    med = [p for p, m in zip(partes, tp["measurement"].split("/"))
           if m == "measurement"]
    tag = [p for p, m in zip(partes, tp["tags"].split("/")) if m != "_"]
    assert med == [a_influx.MEDIDA] and tag == ["246f28000001"]
    serie = tomllib.loads((REPO / "infra" / "series" / "telegraf" /
                           "telegraf.conf").read_text())
    assert ent["client_id"] != serie["inputs"]["mqtt_consumer"][0][
        "client_id"]


def test_panel_de_grafana_y_compose():
    d = json.loads((INFRA / "grafana" / "registrador.json").read_text())
    fuente = yaml.safe_load((REPO / "infra" / "series" / "grafana" /
                             "provisioning" / "datasources" /
                             "influxdb.yaml").read_text())
    uid = fuente["datasources"][0]["uid"]
    x = PS.Nodo(b"\x00" * 6)
    campos = set(json.loads(PS.json_evento(
        E.Evento().bytes(), -60, x)))
    for p in d["panels"]:
        q = p["targets"][0]["query"]
        assert re.search(r'r._field == "(\w+)"', q).group(1) in campos
        assert 'r._measurement == "registrador"' in q
        assert p["datasource"]["uid"] == uid
    c = yaml.safe_load((INFRA / "compose.yaml").read_text())
    s = yaml.safe_load((REPO / "infra" / "series" /
                        "compose.yaml").read_text())
    assert "../series/compose.yaml" in c["include"]
    assert c["services"]["telegraf-registrador"]["image"] == \
        s["services"]["telegraf"]["image"]


def test_web_y_pasarela_usan_los_mismos_temas():
    js = (REPO / "web" / "registrador" / "registrador.js").read_text(
        encoding="utf-8")
    assert re.search(r'BASE = "([^"]+)"', js).group(1) == PS.BASE
    main = (PASARELA / "main.cpp").read_text(encoding="utf-8")
    assert f'BASE[] = "{PS.BASE}"' in main
    for estado in ("normal", "anomalia", "sin_noticias"):
        assert f'"{estado}"' in js
