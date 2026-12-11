"""Pruebas del paquete ble (capítulos 45 y 46), sin radio.

Los ejemplos de bytes salen de las fuentes:
- Core Specification Supplement v12, Part A, §2.1.1-2.1.3: ejemplos
  de datos EIR/AD («Pedometer», «Phone», URI).
- README de python-interface del firmware pvvx/ATC_MiThermometer:
  trama custom 12 16 1a 18 5c c8 ee 38 c1 a4 b0 08 c3 14 ca 0a 50 14
  05 con su decodificación oficial, y una segunda construida con
  custom_format.build.
- Prefijo iBeacon 02 01 06 1A FF 4C 00 02 15 (Wikipedia, iBeacon) y
  cabecera Eddystone 02 01 06 03 03 AA FE (google/eddystone).
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from ble import (ad, balizas, enlace, gatt, rssi,  # noqa: E402
                 termometros)
from ble.__main__ import main as cli  # noqa: E402

h = bytes.fromhex


# ---------- Estructuras AD ----------

def test_css_pedometer():
    r = ad.decodificar(h("0201010A095065646F6D65746572"))
    assert r["flags"] == 0x01
    assert ad.flags_texto(r["flags"]) == ["LE Limited Discoverable"]
    assert r["nombre"] == "Pedometer"


def test_css_phone_con_terminacion():
    datos = h("060950686F6E65050315111F110105010700")
    lista = ad.estructuras(datos)
    assert [e.tipo for e in lista] == [0x09, 0x03, 0x05, 0x07]
    r = ad.decodificar(datos)
    assert r["nombre"] == "Phone"
    assert r["uuids16"] == [0x1115, 0x111F]
    assert lista[2].valor == b"" and lista[3].valor == b""


def test_css_uri():
    datos = h("152416 2F2F7777772E626C7565746F6F74682E636F6D"
              .replace(" ", ""))
    assert ad.decodificar(datos)["uri"] == (0x16, "//www.bluetooth.com")


def test_relleno_con_ceros_termina():
    assert ad.estructuras(h("020106") + bytes(28)) == \
        [ad.EstructuraAD(0x01, b"\x06")]


def test_longitud_que_se_sale_falla():
    with pytest.raises(ad.ErrorAD):
        ad.estructuras(h("0509414243"))       # dice 5, quedan 4


def test_lista_uuid16_impar_falla():
    with pytest.raises(ad.ErrorAD):
        ad.decodificar(h("0403AABBCC"))


def test_construir_es_la_inversa():
    lista = [(0x01, b"\x06"), (0x09, b"Fabrica-45b"),
             (0xFF, h("e502") + b"hola")]
    datos = ad.construir(lista)
    assert [(e.tipo, e.valor) for e in ad.estructuras(datos)] == lista
    assert ad.decodificar(datos)["fabricante"] == {0x02E5: b"hola"}


def test_uuid128_viaja_al_reves():
    texto = gatt.SERVICIO_FABRICA
    crudo = bytes.fromhex(texto.replace("-", ""))[::-1]
    r = ad.decodificar(h("020106") + ad.construir([(0x07, crudo)]))
    assert r["uuids128"] == [texto]
    assert len(h("020106") + ad.construir([(0x07, crudo)])) == 21


def test_uuid_base():
    assert ad.uuid16_a_128(0x180F) == \
        "0000180f-0000-1000-8000-00805f9b34fb"


def test_linea_del_escaner_45a():
    linea = ("ANUNCIO 24:6f:28:aa:bb:cc conectable rssi=-61 "
             "datos=0201061107" + "00" * 16 + ' nombre="x"')
    r = ad.leer_linea_escaner(linea)
    assert r["rssi"] == -61 and r["conectable"]
    assert r["ad"]["flags"] == 6 and len(r["ad"]["uuids128"]) == 1
    assert ad.leer_linea_escaner("# fin de escaneo") is None


def test_cli_decodificar(capsys):
    assert cli(["decodificar", "0201060a09506564"
                               "6f6d65746572"]) == 0
    assert "nombre=Pedometer" in capsys.readouterr().out
    assert cli(["decodificar", "0509"]) == 1


# ---------- GATT ----------

def test_pulso_uint8_con_contacto_y_rr():
    # Lo que envía 46a: flags 0x16, 70 ppm, RR = 878/1024 s.
    r = gatt.pulso(bytes([0x16, 70]) + (878).to_bytes(2, "little"))
    assert r["ppm"] == 70 and r["contacto"] is True
    assert r["rr_s"] == [pytest.approx(878 / 1024)]


def test_pulso_uint16_y_energia():
    r = gatt.pulso(bytes([0x09]) + (300).to_bytes(2, "little")
                   + (1234).to_bytes(2, "little"))
    assert r == {"ppm": 300, "contacto": None, "energia_j": 1234}


def test_temperatura_humedad_bateria():
    assert gatt.temperatura((-1234).to_bytes(2, "little",
                                             signed=True)) == -12.34
    assert gatt.temperatura(h("0080")) is None   # 0x8000 = sin dato
    assert gatt.humedad((4550).to_bytes(2, "little")) == 45.5
    assert gatt.humedad(h("ffff")) is None
    assert gatt.bateria(b"\x64") == 100
    with pytest.raises(ValueError):
        gatt.bateria(b"\x65")


# ---------- Termómetros pvvx / atc1441 ----------

def test_pvvx_ejemplo_del_readme():
    trama = h("12161a185cc8ee38c1a4b008c314ca0a501405")
    r = ad.decodificar(trama)
    m = termometros.decodificar(r["servicio"][0x181A])
    assert m.formato == "pvvx" and m.mac == "A4:C1:38:EE:C8:5C"
    assert (m.temperatura, m.humedad, m.mv) == (22.24, 53.15, 2762)
    assert (m.pila, m.contador, m.flags) == (80, 20, 0x05)


def test_pvvx_segundo_ejemplo_del_readme():
    trama = h("12161a18ccbbaa38c1a477078813ca0a500107")
    sd = ad.decodificar(trama)["servicio"]
    m = termometros.decodificar(sd[0x181A])
    assert (m.temperatura, m.humedad, m.pila) == (19.11, 50.0, 80)
    assert m.mac == "A4:C1:38:AA:BB:CC"


def test_pvvx_y_atc1441_ida_y_vuelta():
    m = termometros.Medida("pvvx", "A4:C1:38:01:02:03", -5.25, 61.5,
                           2950, 77, 9, 0)
    assert termometros.decodificar(termometros.construir_pvvx(m)) == m
    a = termometros.Medida("atc1441", "A4:C1:38:01:02:03", -5.2, 61.0,
                           2950, 77, 9)
    crudo = termometros.construir_atc1441(a)
    assert crudo[6:8] == h("ffcc")        # -52 en big-endian
    assert termometros.decodificar(crudo) == a


def test_formato_desconocido():
    with pytest.raises(termometros.ErrorTermometro):
        termometros.decodificar(bytes(11))   # p. ej., cifrado


# ---------- Balizas ----------

UUID_46 = h("e0e500463478 44b5bdd84504c75dd66f".replace(" ", ""))


def test_ibeacon_prefijo_y_campos():
    mfr = balizas.construir_ibeacon(UUID_46, 1, 46, -59)
    datos = ad.construir([(0x01, b"\x06"), (0xFF, mfr)])
    assert datos[:9] == h("0201061aff4c000215")
    assert len(datos) == 30
    b = balizas.ibeacon(ad.decodificar(datos)["fabricante"][0x004C])
    assert (b.major, b.minor, b.potencia_1m) == (1, 46, -59)
    assert b.uuid.startswith("e0e50046-3478")


def test_eddystone_uid_y_cabecera():
    trama = bytes([0x00, 0xEE]) + UUID_46[:10] + h("000000000046") \
        + b"\0\0"
    datos = ad.construir([(0x01, b"\x06"), (0x03, h("aafe")),
                          (0x16, h("aafe") + trama)])
    assert datos[:7] == h("02010603 03aafe".replace(" ", ""))
    assert datos[7] == 0x17       # longitud que fija Eddystone-UID
    r = balizas.eddystone(ad.decodificar(datos)["servicio"][0xFEAA])
    assert r["potencia_0m"] == -18 and r["instancia"] == "000000000046"


def test_eddystone_tlm():
    t = (bytes([0x20, 0x00]) + (3300).to_bytes(2, "big")
         + int(23.5 * 256).to_bytes(2, "big", signed=True)
         + (1000).to_bytes(4, "big") + (36000).to_bytes(4, "big"))
    assert len(t) + 3 == 0x11
    r = balizas.eddystone(t)
    assert (r["mv"], r["temperatura"]) == (3300, 23.5)
    assert (r["anuncios"], r["segundos"]) == (1000, 3600.0)
    sin = t[:4] + h("8000") + t[6:]
    assert balizas.eddystone(sin)["temperatura"] is None


def test_eddystone_url_ida_y_vuelta():
    c = balizas.codificar_url("https://www.bluetooth.com/")
    assert c == bytes([0x01]) + b"bluetooth" + bytes([0x00])
    r = balizas.eddystone(bytes([0x10, 0xEB]) + c)
    assert r["url"] == "https://www.bluetooth.com/"
    with pytest.raises(balizas.ErrorBaliza):
        balizas.codificar_url("https://" + "a" * 20 + ".com")


# ---------- Enlace: canales, tiempos, caudal, consumo ----------

def test_canales_le():
    f = [enlace.frecuencia_le(k) for k in range(40)]
    assert sorted(f) == list(range(2402, 2481, 2))   # 40 distintos
    assert (f[37], f[38], f[39]) == (2402, 2426, 2480)
    assert (f[0], f[10], f[11], f[36]) == (2404, 2424, 2428, 2478)
    with pytest.raises(ValueError):
        enlace.frecuencia_le(40)


def test_anuncio_no_pisa_wifi_1_6_11():
    for k in (37, 38, 39):
        assert enlace.margen_anuncio(k, norma="g") > 0
    # Un canal de datos en mitad del canal 6 sí se solapa.
    assert enlace.margen_anuncio(17) < 0


def test_tiempos_en_el_aire():
    assert enlace.tiempo_paquete_us(2) == 80        # PDU vacía en 1M
    assert enlace.tiempo_paquete_us(39) == 376      # anuncio de 31 B
    assert enlace.tiempo_paquete_us(2, "2M") == 44
    # Extremos de la tabla 2.1 del Core (Coded): 462 y 17040 µs.
    assert enlace.tiempo_paquete_us(2, "S2") == 462
    assert enlace.tiempo_paquete_us(257, "S8") == 17040
    assert enlace.evento_anuncio_us(31) == 3 * 376


def test_caudal_limites():
    # Nunca supera la velocidad del PHY, y 2M mejora a 1M.
    c1 = enlace.caudal_kbit_s(7.5, 247, 251, "1M")
    c2 = enlace.caudal_kbit_s(7.5, 247, 251, "2M")
    assert 0 < c1 < 1000 and c1 < c2 < 2000
    # Sin DLE ni MTU grande: 20 B útiles por paquete.
    assert enlace.util_por_paquete(23, 27) == 20
    assert enlace.caudal_kbit_s(7.5, 23, 27) < c1
    # Intervalo demasiado corto para un solo par: caudal nulo.
    assert enlace.caudal_kbit_s(1.0, 247, 251, "S8") == 0


def test_consumo_y_autonomia():
    i = enlace.corriente_media_ua(100.0, 10.0, 7.0)   # 100 µC cada 10 s
    assert i == pytest.approx(17.0)
    assert enlace.autonomia_dias(1000, 1000) == pytest.approx(1000 / 24)


# ---------- RSSI ----------

def test_friis_a_un_metro():
    assert rssi.perdidas_espacio_libre_db(1.0) == \
        pytest.approx(40.2, abs=0.05)
    # Doblar la distancia suma 6 dB en espacio libre.
    assert rssi.perdidas_espacio_libre_db(2) - \
        rssi.perdidas_espacio_libre_db(1) == pytest.approx(6.02, 0.01)


def test_modelo_sin_ruido_es_exacto():
    d = np.array([0.5, 1, 2, 8])
    est = rssi.distancia(rssi.rssi_modelo(d, -59, 2.0), -59, 2.0)
    assert np.allclose(est, d)


def test_ajuste_recupera_parametros():
    d = np.geomspace(0.5, 10, 20)
    a, n = rssi.ajustar(d, rssi.rssi_modelo(d, -62.0, 2.7))
    assert (a, n) == (pytest.approx(-62.0), pytest.approx(2.7))


def test_simulacion_error_multiplicativo():
    s = rssi.simular([1, 4], -59, 2.0, 6.0, muestras=20000)
    # Mediana ≈ distancia real; p90/p10 ≈ factor^(2·1,28).
    assert s["p50"] == pytest.approx([1, 4], rel=0.05)
    f = rssi.factor_error(6.0, 2.0)
    assert s["p90"][1] / s["p50"][1] == pytest.approx(f ** 1.2816,
                                                      rel=0.05)
    # Promediar 9 lecturas independientes estrecha el reparto.
    s9 = rssi.simular([4], -59, 2.0, 6.0, muestras=20000, k=9)
    assert s9["p90"][0] - s9["p10"][0] < s["p90"][1] - s["p10"][1]
    assert math.isclose(rssi.factor_error(6.0, 2.0, 9),
                        rssi.factor_error(2.0, 2.0))


def test_url_de_la_solucion_46_e15():
    # La trama de soluciones/46-e15-baliza-url: 10 EE 01 espressif 00.
    c = balizas.codificar_url("https://www.espressif.com/")
    assert c == b"\x01espressif\x00" and len(c) - 1 <= 17
    trama = bytes([0x10, 0xEE]) + c
    datos = ad.construir([(0x01, b"\x06"), (0x03, h("aafe")),
                          (0x16, h("aafe") + trama)])
    assert len(datos) <= 31
    url = balizas.eddystone(ad.decodificar(datos)["servicio"][0xFEAA])
    assert url["url"] == "https://www.espressif.com/"
