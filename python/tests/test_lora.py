"""Pruebas del paquete lora (capítulo 51).

El tiempo en el aire se compara con valores publicados: las pruebas de la
calculadora de tiempo en el aire que enlaza The Things Network
(github.com/avbentem/airtime-calculator, src/lora/Airtime.test.ts, cotejadas por
su autor con la hoja de cálculo de Semtech). Allí «size» es la longitud total
del paquete (PHYPayload), preámbulo de 8 símbolos, cabecera explícita, CRC y
optimización de baja tasa automática en SF11 y SF12 a 125 kHz.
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

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI.parent))

from lora import aire, alcance, carga, ttn  # noqa: E402
from mqtt import broker_local  # noqa: E402

WEB = AQUI.parent.parent / "web" / "lora" / "decodificador_ttn.js"

# (tamaño, SF, BW kHz, CR, ms publicados)
PUBLICADOS = [
    (14, 7, 125, 1, 46.336), (15, 7, 125, 1, 46.336), (16, 7, 125, 1, 51.456), (25, 7, 125, 1, 61.696),
    (14, 7, 250, 1, 23.168), (16, 7, 250, 1, 25.728), (25, 7, 250, 1, 30.848),
    (14, 7, 125, 4, 61.696), (16, 7, 125, 4, 69.888), (25, 7, 125, 4, 86.272),
    (14, 7, 250, 4, 30.848), (16, 7, 250, 4, 34.944), (25, 7, 250, 4, 43.136),
    (14, 8, 125, 1, 82.432), (15, 8, 125, 1, 92.672), (25, 8, 125, 1, 113.152),
    (14, 11, 125, 1, 659.456), (16, 11, 125, 1, 659.456), (25, 11, 125, 1, 823.296),
]


@pytest.mark.parametrize("pl,sf,bw,cr,esperado", PUBLICADOS)
def test_tiempo_en_aire_frente_a_la_calculadora_de_ttn(pl, sf, bw, cr, esperado):
    assert aire.tiempo_en_aire_sx127x(pl, sf, bw * 1e3, cr) * 1e3 == pytest.approx(esperado, abs=0.005)


@pytest.mark.parametrize("pl,sf,bw,cr,esperado", PUBLICADOS)
def test_la_formula_del_sx1262_coincide_desde_sf7(pl, sf, bw, cr, esperado):
    # 28 + 16·CRC del SX1276 es lo mismo que N_bit_CRC + 8 + 20 del SX1261/2
    assert aire.tiempo_en_aire_sx126x(pl, sf, bw * 1e3, cr) * 1e3 == pytest.approx(esperado, abs=0.005)


def test_sf5_y_sf6_del_sx1262_usan_6_25_simbolos():
    # Sin carga útil, los símbolos son preámbulo + 6,25 + 8 + (CR+4)·ceil((16+20−4SF)/(4SF))
    ts = aire.duracion_simbolo(6, 125e3)
    n = 8 + 6.25 + 8 + math.ceil((16 - 24 + 20) / 24) * 5
    assert aire.tiempo_en_aire_sx126x(0, 6, 125e3) == pytest.approx(n * ts)


def test_cada_sf_duplica_el_simbolo_y_la_tasa_cae():
    for sf in range(7, 12):
        assert aire.duracion_simbolo(sf + 1, 125e3) == pytest.approx(2 * aire.duracion_simbolo(sf, 125e3))
        assert aire.tasa_bits(sf + 1, 125e3) < aire.tasa_bits(sf, 125e3)
    # TTN («Spreading Factors»): SF7 y CR 4/5 dan 5,5, 10,9 y 21,9 kbit/s a 125, 250 y 500 kHz
    for bw, kb in ((125, 5.5), (250, 10.9), (500, 21.9)):
        assert aire.tasa_bits(7, bw * 1e3) / 1e3 == pytest.approx(kb, abs=0.05)


def test_optimizacion_de_baja_tasa_a_partir_de_16_ms():
    assert not aire.ldro_necesaria(10, 125e3)      # 8,2 ms
    assert aire.ldro_necesaria(11, 125e3)          # 16,4 ms
    assert not aire.ldro_necesaria(11, 250e3)      # 8,2 ms: LongFast de Meshtastic
    assert aire.ldro_necesaria(12, 250e3)          # 16,4 ms


def test_ruido_termico_y_figura_de_ruido_implicita():
    assert aire.piso_ruido_dbm(1) == pytest.approx(-173.98, abs=0.01)
    assert aire.piso_ruido_dbm(125e3) == pytest.approx(-123.0, abs=0.05)
    nfs = [aire.figura_ruido_implicita_db(sf) for sf in range(7, 13)]
    assert all(5.5 < nf < 8 for nf in nfs)         # un receptor de bajo ruido real


def test_friis_coincide_con_la_formula_practica():
    # 32,45 + 20·log₁₀(f en MHz) + 20·log₁₀(d en km)
    for d_km in (0.1, 1, 10):
        practica = 32.45 + 20 * math.log10(869.525) + 20 * math.log10(d_km)
        assert aire.perdidas_espacio_libre_db(d_km * 1e3, 869.525e6) == pytest.approx(practica, abs=0.01)
    l = aire.perdidas_espacio_libre_db(7000, 868e6)
    assert aire.distancia_espacio_libre(l, 868e6) == pytest.approx(7000)
    l = aire.perdidas_espacio_libre_db(1, 868e6) + 35 * math.log10(500)
    assert aire.distancia_exponente(l, 868e6, 3.5) == pytest.approx(500)


def test_fresnel_casos_limite():
    f = 869.525e6
    assert aire.radio_fresnel(1e-6, 10000, f) < 1e-3             # en la antena, casi cero
    centro = aire.radio_fresnel(5000, 5000, f)
    assert centro == pytest.approx(0.5 * math.sqrt(aire.longitud_onda(f) * 10000))
    assert aire.radio_fresnel(5000, 5000, f, n=2) == pytest.approx(math.sqrt(2) * centro)
    assert aire.horizonte_radio(0, 0) == 0
    assert aire.abultamiento_tierra(5000, 5000) == pytest.approx(25e6 / (2 * 4 / 3 * 6.371e6))


def test_espera_del_ciclo_de_trabajo():
    assert aire.espera_ciclo_trabajo(0.1, 0.01) == pytest.approx(9.9)
    assert aire.mensajes_por_hora(0.144, 0.01) == 250


# --- carga útil y TTN ---------------------------------------------------------
def test_carga_ida_y_vuelta_y_signo():
    b = carga.codificar(-12.34, 3712, 300)
    assert b == bytes([0xFB, 0x2E, 0x0E, 0x80, 300 & 0xFF])
    assert carga.decodificar(b) == {"temperatura_c": -12.34, "bateria_v": 3.712, "contador": 44}
    with pytest.raises(ValueError):
        carga.decodificar(b"\x00\x01")


@pytest.mark.skipif(shutil.which("node") is None, reason="sin Node.js")
def test_el_decodificador_javascript_da_lo_mismo():
    for t, mv, n in ((21.37, 3712, 7), (-5.0, 0, 255), (0.01, 65535, 0)):
        b = list(carga.codificar(t, mv, n))
        js = ("const d=require(%r); console.log(JSON.stringify(d.decodeUplink({bytes:%s,fPort:1})))"
              % (str(WEB), json.dumps(b)))
        r = json.loads(subprocess.run(["node", "-e", js], capture_output=True, text=True, check=True).stdout)
        assert r["data"] == pytest.approx(carga.decodificar(b))


# Mensaje de ejemplo de la documentación de The Things Stack («MQTT Server»)
EJEMPLO_TTS = {
    "end_device_ids": {"device_id": "dev1", "application_ids": {"application_id": "app1"},
                       "dev_eui": "4200000000000000", "join_eui": "4200000000000000", "dev_addr": "01DA1F15"},
    "uplink_message": {
        "session_key_id": "AWiZpAyXrAfEkUNkBljRoA==", "f_port": 15, "frm_payload": "VGVtcGVyYXR1cmUgPSAwLjA=",
        "rx_metadata": [{"gateway_ids": {"gateway_id": "eui-0242020000247803", "eui": "0242020000247803"},
                         "time": "2019-01-29T13:02:34.981Z", "timestamp": 1283325000, "rssi": -35, "snr": 5}],
        "settings": {"data_rate": {"lora": {"bandwidth": 125000, "spreading_factor": 7}},
                     "coding_rate": "4/6", "frequency": "868500000"}}}


def test_lee_el_ejemplo_de_la_documentacion():
    s = ttn.leer_subida(json.dumps(EJEMPLO_TTS))
    assert s.dispositivo == "dev1" and s.f_port == 15
    assert s.bytes == b"Temperature = 0.0"
    assert (s.sf, s.bw_hz, s.frecuencia_hz) == (7, 125000, 868500000)
    assert s.mejor_rssi == -35 and s.mejor_snr == 5


def test_subida_del_nodo_51d_sin_decodificador_en_ttn():
    m = json.loads(json.dumps(EJEMPLO_TTS))
    m["uplink_message"]["frm_payload"] = base64.b64encode(carga.codificar(21.5, 3900, 9)).decode()
    s = ttn.leer_subida(json.dumps(m))
    assert s.datos == {"temperatura_c": 21.5, "bateria_v": 3.9, "contador": 9}
    linea = ttn.a_linea_influx(s, 1)
    assert linea.startswith("lorawan,dispositivo=dev1,sf=7 ")
    assert "temperatura_c=21.5" in linea and "rssi=-35.0" in linea and linea.endswith(" 1")


@pytest.mark.skipif(not broker_local.disponible(), reason="sin Mosquitto")
def test_de_ttn_a_python_por_mqtt():
    import paho.mqtt.client as mqtt

    recibidas = []
    with broker_local.BrokerLocal() as b:
        sub = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
        sub.on_message = lambda c, u, m: recibidas.append(ttn.leer_subida(m.payload))
        sub.connect("127.0.0.1", b.puerto)
        sub.subscribe("v3/app1@ttn/devices/+/up")
        sub.loop_start()
        time.sleep(0.3)
        pub = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
        pub.connect("127.0.0.1", b.puerto)
        pub.publish("v3/app1@ttn/devices/dev1/up", json.dumps(EJEMPLO_TTS), qos=0).wait_for_publish()
        for _ in range(50):
            if recibidas:
                break
            time.sleep(0.05)
        sub.loop_stop()
        pub.disconnect()
        sub.disconnect()
    assert recibidas and recibidas[0].dispositivo == "dev1"


# --- prueba de alcance ---------------------------------------------------------
def _csv_sintetico(ruta: Path, n_exp: float = 2.7, a0: float = -40.0):
    """Camina hacia el este desde la baliza y genera RSSI = A − 10·n·log₁₀(d); salta la seq 5."""
    lat0, lon0 = 41.3870, 2.1700
    filas = ["ms,seq,lat,lon,alt_m,sats,rssi_dbm,snr_db"]
    for i in range(1, 30):
        if i == 5:
            continue
        d = 50.0 * i
        lon = lon0 + math.degrees(d / (6_371_000 * math.cos(math.radians(lat0))))
        rssi = a0 - 10 * n_exp * math.log10(d)
        filas.append(f"{i * 10000},{i},{lat0:.6f},{lon:.6f},12.0,8,{rssi:.2f},{-5 + 0.1 * i:.2f}")
    filas.append("123,99,0.000000,0.000000,0.0,0,-120.0,-15.0")     # sin posición: se ignora
    filas.append("1234,10")                                          # línea cortada por un apagón
    ruta.write_text("\n".join(filas) + "\n", encoding="utf-8")
    return (lat0, lon0)


def test_alcance_ajusta_el_exponente_y_cuenta_perdidos(tmp_path):
    base = _csv_sintetico(tmp_path / "ALCANCE.CSV")
    pts = alcance.con_distancias(alcance.leer_csv(tmp_path / "ALCANCE.CSV"), base)
    assert len(pts) == 28
    assert pts[0].d_m == pytest.approx(50, rel=1e-3)
    assert alcance.perdidos(pts) == (28, 1)
    a0, n = alcance.ajustar_exponente(pts)
    assert n == pytest.approx(2.7, abs=0.01) and a0 == pytest.approx(-40, abs=0.1)


def test_alcance_dibuja_mapa_y_grafica(tmp_path):
    base = _csv_sintetico(tmp_path / "ALCANCE.CSV")
    pts = alcance.con_distancias(alcance.leer_csv(tmp_path / "ALCANCE.CSV"), base)
    alcance.grafica(pts, tmp_path / "a.png")
    assert (tmp_path / "a.png").stat().st_size > 10_000
    pytest.importorskip("folium")
    alcance.mapa(pts, base, tmp_path / "a.html")
    assert "baliza fija" in (tmp_path / "a.html").read_text(encoding="utf-8")


def test_secuencia_de_16_bits_da_la_vuelta():
    p = alcance.Punto(0, 65535, 1, 1, 0, 5, -100, 0)
    q = alcance.Punto(0, 1, 1, 1, 0, 5, -100, 0)
    assert alcance.perdidos([p, q]) == (2, 1)


# --- el código C++ usa el mismo formato que Python ------------------------------
PROY = AQUI.parent.parent / "proyectos"


def test_el_csv_del_51c_tiene_las_columnas_de_python():
    src = (PROY / "51c-prueba-de-alcance" / "src" / "main.cpp").read_text(encoding="utf-8")
    assert ",".join(alcance.CAMPOS) in src


def test_la_carga_del_51d_es_la_de_python():
    src = (PROY / "51d-nodo-lorawan-ttn" / "src" / "main.cpp").read_text(encoding="utf-8")
    assert "uint8_t carga[5]" in src and carga.LARGO == 5


@pytest.mark.skipif(shutil.which("node") is None, reason="sin Node.js")
def test_solucion_51_13_decodificador_de_8_bytes():
    import struct
    js_8 = WEB.with_name("decodificador_ttn_8b.js")
    b = list(struct.pack(">hHBBH", -1234, 3712, 9, 101, 10132))
    js = ("const d=require(%r); console.log(JSON.stringify("
          "d.decodeUplink({bytes:%s,fPort:1})))" % (str(js_8), json.dumps(b)))
    r = json.loads(subprocess.run(["node", "-e", js], capture_output=True,
                                  text=True, check=True).stdout)
    assert r["data"] == {"temperatura_c": -12.34, "bateria_v": 3.712,
                         "contador": 9, "humedad_pct": 50.5,
                         "presion_hpa": 1013.2}
