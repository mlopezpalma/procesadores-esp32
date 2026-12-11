"""Pruebas del rastreador GPS por LoRa (capítulo 78).

1. La carga útil de 11 bytes: ida y vuelta, resolución, saturación y signo;
   el decodificador de TTN en JavaScript da lo mismo que Python.
2. La geovalla: la aproximación equirectangular frente al haversine, la
   histéresis del círculo (igual que gps.geo.geovalla) y el polígono.
3. La planificación de envíos: en un día simulado nunca se pasa de 30 s de
   aire en 24 h, respeta el silencio del 1 % tras cada envío y la alarma
   sale enseguida con SF7.
4. carga.h, geovalla.h y planificador.h (proyecto 78a), compilados con g++,
   dan lo mismo que Python.
5. El servidor entiende TTN, la pasarela 51e y Meshtastic; de punta a punta
   por un Mosquitto local, la posición llega retenida y la alarma, una vez.
6. El modelo de energía cuadra en sus casos límite.
"""
from __future__ import annotations

import base64
import json
import math
import shutil
import subprocess
import sys
import time
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from gps.geo import distancia_haversine, geovalla  # noqa: E402
from lora.aire import tiempo_en_aire_sx126x  # noqa: E402
from rastreador import carga, energia, planificador as PL, simulacion as S  # noqa: E402
from rastreador.geovalla import Circulo, Poligono, dentro_poligono, distancia_local  # noqa: E402
from rastreador.mapa_vivo import Rutas, dibujar  # noqa: E402
from rastreador.servidor import Servidor, trama_p2p  # noqa: E402

AQUI = Path(__file__).resolve().parent
REPO = AQUI.parents[1]
FIRMWARE = REPO / "proyectos" / "78a-nodo-rastreador" / "src"
JS = REPO / "web" / "lora" / "decodificador_ttn_78.js"
MOTIVOS = ["espera", "ciclo", "cuota", "alarma", "movimiento", "latido"]


# ---------------------------------------------------------------- carga útil
def test_carga_ida_y_vuelta_con_su_resolucion():
    b = carga.codificar(41.38712, 2.16999, 35.4, 4.6, 3712, True, True, False, True, 9)
    assert len(b) == carga.LARGO
    d = carga.decodificar(b)
    assert abs(d["lat"] - 41.38712) <= 90 / 2 ** 24          # medio paso
    assert abs(d["lon"] - 2.16999) <= 180 / 2 ** 24
    assert (d["alt_m"], d["vel_kmh"], d["sats"]) == (35, 5, 9)
    assert d["bateria_v"] == pytest.approx(3.71)
    assert d["fijo"] and d["fuera"] and not d["movimiento"] and d["alarma"]
    # Un paso de latitud son ≈ 1,19 m en el suelo
    assert distancia_haversine(0, 0, 90 / 2 ** 23, 0) == pytest.approx(1.193, abs=1e-3)


def test_carga_signo_y_saturacion():
    d = carga.decodificar(carga.codificar(-33.9, -70.7, -12, 400, 1500, False, False, True, False, 20))
    assert d["lat"] == pytest.approx(-33.9, abs=1e-5) and d["lon"] == pytest.approx(-70.7, abs=2e-5)
    assert (d["alt_m"], d["vel_kmh"], d["bateria_v"], d["sats"]) == (-12, 255, 2.0, 15)
    assert carga.decodificar(carga.codificar(90, 180, 0, 0, 5000, 1, 0, 0, 0, 0))["lat"] < 90
    with pytest.raises(ValueError):
        carga.decodificar(b"\x00" * 10)


@pytest.mark.skipif(shutil.which("node") is None, reason="sin Node.js")
def test_decodificador_ttn_en_javascript_da_lo_mismo():
    for args in ((41.38712, 2.16999, 35, 5, 3712, 1, 1, 0, 1, 9),
                 (-33.9, -70.7, -12, 255, 2000, 0, 0, 1, 0, 15)):
        b = list(carga.codificar(*args))
        js = f"const d=require({str(JS)!r}); console.log(JSON.stringify(d.decodeUplink({{bytes:{b}}})))"
        r = json.loads(subprocess.run(["node", "-e", js], capture_output=True, text=True,
                                      check=True).stdout)
        py = carga.decodificar(bytes(b))
        for k, v in py.items():
            assert r["data"][k] == pytest.approx(v), k


# ---------------------------------------------------------------- geovalla
@pytest.mark.parametrize("d_km", [0.1, 1.0, 5.0])
def test_equirectangular_frente_a_haversine(d_km):
    lat0, lon0 = 41.387, 2.17
    for rumbo in range(0, 360, 30):
        a = math.radians(rumbo)
        lat = lat0 + math.degrees(d_km * 1000 * math.cos(a) / 6_371_000)
        lon = lon0 + math.degrees(d_km * 1000 * math.sin(a) / 6_371_000 / math.cos(math.radians(lat0)))
        h = distancia_haversine(lat0, lon0, lat, lon)
        assert abs(distancia_local(lat0, lon0, lat, lon) - h) / h < 1e-3


def test_circulo_con_histeresis_igual_que_el_23b():
    puntos = [S.ruta_ejemplo(t) for t in range(0, 86_400, 30)]
    v = Circulo(*S.CASA, 300, 20)
    nuestros = [(i, e) for i, p in enumerate(puntos) if (e := v.actualizar(*p))]
    assert nuestros == geovalla(puntos, S.CASA, 300, 20)
    assert [e for _, e in nuestros] == ["salida", "entrada"]


def test_poligono_cruce_de_rayos():
    c = [(41.0, 2.0), (41.0, 2.01), (41.01, 2.01), (41.01, 2.0)]
    assert dentro_poligono(c, 41.005, 2.005)
    assert not dentro_poligono(c, 41.02, 2.005)
    ele = [(0, 0), (0, 0.02), (0.01, 0.02), (0.01, 0.01), (0.02, 0.01), (0.02, 0)]   # forma de L
    assert dentro_poligono(ele, 0.015, 0.005) and not dentro_poligono(ele, 0.015, 0.015)
    p = Poligono(c)
    assert p.actualizar(41.02, 2.005) == "salida" and p.actualizar(41.005, 2.005) == "entrada"


# ---------------------------------------------------------------- planificación
@pytest.mark.parametrize("sf", [7, 8, 9, 10, 11, 12])
def test_un_dia_respeta_cuota_y_ciclo_de_trabajo(sf):
    toa = round(tiempo_en_aire_sx126x(24, sf, 125e3) * 1000)
    ev = S.simular(toa, 2 * 86_400)
    assert S.aire_maximo_24h(ev, toa) <= 30.0                  # TTN: 30 s/día
    envios = [e["t"] for e in ev if e["envio"]]
    huecos = [b - a for a, b in zip(envios, envios[1:])]
    assert min(huecos) >= math.ceil(toa * 99 / 1000)           # 1 %: 99·T(aire)
    assert sum(e["alarma"] for e in ev) == 4                   # salida y entrada, dos días


def test_alarma_rapida_a_sf7():
    ev = S.simular(62, 86_400)
    cruce = next(t for t in range(8 * 3600, 9 * 3600)
                 if distancia_local(*S.CASA, *S.ruta_ejemplo(t)) > 320)
    alarma = next(e["t"] for e in ev if e["alarma"])
    assert 0 <= alarma - cruce <= 60 + 3                       # un despertar en movimiento


def test_planificador_casos_simples():
    r, e = PL.Reglas(), PL.Estado()
    d = PL.decidir(e, r, 100, 0.0, False)
    assert d.enviar and d.motivo == "latido"
    e.t = 5
    d = PL.decidir(e, r, 100, 500.0, True)                     # alarma, pero en silencio
    assert not d.enviar and d.motivo == "ciclo" and d.dormir == 10
    e.t = 10
    assert PL.decidir(e, r, 100, 500.0, True).enviar
    vacio = PL.Estado(cubo=0)
    d = PL.decidir(vacio, r, 1000, 0.0, True)
    assert d.motivo == "cuota" and d.dormir == math.ceil(1000 * 86_400 / 25_000)


@pytest.fixture(scope="module")
def arnes(tmp_path_factory):
    gpp = shutil.which("g++")
    if gpp is None:
        pytest.skip("no hay g++ en este PC")
    exe = tmp_path_factory.mktemp("arnes77") / "arnes_rastreador"
    subprocess.run([gpp, "-O2", "-std=c++17", "-I", str(FIRMWARE), str(AQUI / "arnes_rastreador.cpp"),
                    "-o", str(exe)], check=True)
    return exe


def test_cpp_igual_que_python(arnes):
    import random
    rnd = random.Random(77)
    lineas, esperado = [], []
    for _ in range(300):                                        # carga útil
        a = (rnd.uniform(-89, 89), rnd.uniform(-179, 179), rnd.uniform(-100, 3000),
             rnd.uniform(0, 300), rnd.randint(1500, 4700), rnd.randint(0, 15), rnd.randint(0, 20))
        lineas.append("c %.7f %.7f %.2f %.2f %d %d %d" % a)
        a = tuple(float(x) if "." in x else int(x) for x in lineas[-1].split()[1:])
        ban = a[5]
        esperado.append(carga.codificar(*a[:5], bool(ban & 1), bool(ban & 2), bool(ban & 4),
                                        bool(ban & 8), a[6]).hex())
    lineas.append(f"v {S.CASA[0]} {S.CASA[1]} 300 20")          # geovalla
    v = Circulo(*S.CASA, 300, 20)
    for t in range(0, 86_400, 60):
        la, lo = S.ruta_ejemplo(t)
        lineas.append(f"p {la:.9f} {lo:.9f}")
        ev = v.actualizar(round(la, 9), round(lo, 9))
        esperado.append((0 if ev is None else (1 if ev == "salida" else 2),
                         distancia_local(*S.CASA, round(la, 9), round(lo, 9))))
    e, reglas, t = PL.Estado(), PL.Reglas(), 0                  # planificador
    for _ in range(2000):
        t += rnd.choice([3, 10, 60, 300, 900])
        toa, movido, al = rnd.choice([62, 206, 1483]), rnd.choice([0.0, 30.0]), rnd.random() < 0.05
        e.t = t
        d = PL.decidir(e, reglas, toa, movido, al)
        lineas.append(f"d {t} {toa} {movido} {int(al)}")
        esperado.append((int(d.enviar), d.dormir, MOTIVOS.index(d.motivo), e.cubo))
    r = subprocess.run([str(arnes)], input="\n".join(lineas) + "\n", capture_output=True, text=True,
                       check=True)
    salida = r.stdout.splitlines()
    assert len(salida) == len(esperado)
    for s, x in zip(salida, esperado):
        if isinstance(x, str):
            assert s == x
        elif len(x) == 2:
            ev, dist = s.split()
            assert int(ev) == x[0] and float(dist) == pytest.approx(x[1], abs=1e-3)
        else:
            assert tuple(int(c) for c in s.split()) == x


# ---------------------------------------------------------------- servidor
def _json_51e(trama: bytes) -> bytes:
    """Lo que publica la pasarela 51e: el texto escapado byte a byte (\\u00XX)."""
    texto = "".join(chr(b) if 0x20 <= b < 0x7F and chr(b) not in '"\\' else
                    (("\\" + chr(b)) if chr(b) in '"\\' else f"\\u{b:04x}") for b in trama)
    return ('{"texto":"%s","bytes":%d,"rssi":-97.0,"snr":6.25,"df_hz":-1200,"sf":9,'
            '"frecuencia":869525000}' % (texto, len(trama))).encode()


def test_servidor_entiende_las_tres_fuentes():
    s = Servidor(Circulo(*S.CASA, 300))
    fuera = carga.codificar(41.40, 2.19, 20, 4, 3800, True, True, True, True, 8)
    ttn = {"end_device_ids": {"device_id": "perro-01"},
           "uplink_message": {"f_port": 1, "frm_payload": base64.b64encode(fuera).decode(),
                              "rx_metadata": [{"rssi": -110}, {"rssi": -95}],
                              "settings": {"data_rate": {"lora": {"spreading_factor": 9}}}}}
    sal = s.procesar("v3/rastreo@ttn/devices/perro-01/up", json.dumps(ttn).encode(), ahora=1.0)
    assert sal[0][0] == "rastreador/perro-01/posicion" and sal[0][2] is True
    p = json.loads(sal[0][1])
    assert (p["fuente"], p["rssi"], p["sf"]) == ("ttn", -95, 9) and p["fuera_servidor"]
    assert sal[1][0] == "rastreador/perro-01/alarma" and json.loads(sal[1][1])["evento"] == "salida"
    casa = carga.codificar(*S.CASA, 20, 0, 3800, True, False, False, False, 8)
    sal = s.procesar("libro/lora/a1b2c3/rx", _json_51e(trama_p2p(0x22AB, casa)), ahora=2.0)
    assert sal[0][0] == "rastreador/p2p-22ab/posicion" and json.loads(sal[0][1])["rssi"] == -97.0
    sal = s.procesar("malla/!a1b2c3d4/POSITION_APP",
                     json.dumps({"de": "!a1b2c3d4", "lat": 41.3871, "lon": 2.1701, "alt_m": 12,
                                 "sats": 7}).encode(), ahora=3.0)
    assert sal[0][0] == "rastreador/mesh-a1b2c3d4/posicion" and len(sal) == 1
    assert s.procesar("libro/lora/x/rx", b'{"texto":"hola"}') == []
    assert s.procesar("v3/a/devices/b/up", b"no es json") == []


def test_de_punta_a_punta_por_mosquitto(tmp_path):
    from mqtt.broker_local import BrokerLocal, disponible
    if not disponible():
        pytest.skip("sin Mosquitto")
    import paho.mqtt.client as mqtt
    s = Servidor(Circulo(*S.CASA, 300))
    eventos = S.simular(62, 86_400)
    recibidos = []
    with BrokerLocal() as b:
        srv = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, "servidor")

        def al_recibir(c, _u, m):
            for tema, texto, ret in s.procesar(m.topic, m.payload):
                c.publish(tema, texto, qos=1, retain=ret)
        srv.on_message = al_recibir
        srv.connect("127.0.0.1", b.puerto)
        srv.subscribe("libro/lora/+/rx", qos=1)
        srv.loop_start()
        panel = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, "panel")
        panel.on_message = lambda c, u, m: recibidos.append(m)
        panel.connect("127.0.0.1", b.puerto)
        panel.subscribe("rastreador/+/#", qos=1)
        panel.loop_start()
        pasarela = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, "pasarela-51e")
        pasarela.connect("127.0.0.1", b.puerto)
        pasarela.loop_start()
        enviados = [e for e in eventos if e["envio"]]
        for e in enviados:
            cu = carga.codificar(e["lat"], e["lon"], 20, 4, 3800, True, e["fuera"], False, e["alarma"], 8)
            pasarela.publish("libro/lora/a1b2c3/rx", _json_51e(trama_p2p(0x0077, cu)), qos=1).wait_for_publish()
        limite = time.time() + 10
        while sum(m.topic.endswith("posicion") for m in recibidos) < len(enviados) and time.time() < limite:
            time.sleep(0.05)
        tarde = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, "tarde")   # llega después: ve el retenido
        retenidos = []
        tarde.on_message = lambda c, u, m: retenidos.append(m)
        tarde.connect("127.0.0.1", b.puerto)
        tarde.subscribe("rastreador/+/posicion")
        tarde.loop_start()
        time.sleep(0.5)
        for c in (srv, panel, pasarela, tarde):
            c.loop_stop()
    alarmas = [json.loads(m.payload)["evento"] for m in recibidos if m.topic.endswith("alarma")]
    assert alarmas == ["salida", "entrada"]
    assert sum(m.topic.endswith("posicion") for m in recibidos) == len(enviados)
    assert len(retenidos) == 1 and retenidos[0].retain
    rutas = Rutas()
    for m in recibidos:
        rutas.meter(m.topic, m.payload)
    html = dibujar(rutas, tmp_path / "mapa.html", valla=(*S.CASA, 300))
    assert 'http-equiv="refresh"' in html.read_text(encoding="utf-8")


# ---------------------------------------------------------------- energía
def test_energia_casos_limite():
    c = energia.Consumos()
    sin_nada = energia.Perfil(horas_mov=0, t_desp_parado=1e12, t_env_parado=1e12)
    r = energia.corriente_media(c, sin_nada, 0.06)
    assert r["media"] == pytest.approx(energia.reposo(c), rel=1e-6)      # solo duerme
    base = energia.corriente_media(c, energia.Perfil(), 0.06)
    assert base["frac_despertar"] + base["frac_envio"] + base["frac_reposo"] == pytest.approx(1)
    p2p = energia.corriente_media(c, energia.Perfil(lorawan=False), 0.06)
    assert p2p["media"] < base["media"]                                   # sin ventanas de bajada
    assert energia.autonomia_dias(3000, base["media"]) > 60
