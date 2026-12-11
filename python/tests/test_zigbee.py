"""Pruebas del paquete zigbee (capítulos 47 y 48), sin radio.

- Canales y tiempos de IEEE 802.15.4 frente a la norma y las hojas de datos.
- Bytes de un informe ZCL y octetos de cada capa.
- Código de instalación: vectores de AN1089 y de la especificación Smart
  Energy; AES-128 con el vector de FIPS-197.
- Archivo OTA: cabecera de 56 octetos y coherencia con el proyecto 48e.
- Converter de Zigbee2MQTT: sintaxis y estructura con Node, y coherencia
  con el cluster propio del proyecto 47g.
- Mapa de la red a partir de la salida del 48a.
"""
from __future__ import annotations

import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI.parent))

from zigbee import codigo_instalacion as ic  # noqa: E402
from zigbee import mapa, ota, radio, trama  # noqa: E402
from zigbee.aes128 import cifrar_bloque  # noqa: E402

REPO = AQUI.parent.parent
P47G = REPO / "proyectos" / "47g-cluster-propio"
P48E = REPO / "proyectos" / "48e-ota-zigbee"
Z2M = REPO / "z2m"


# --- radio --------------------------------------------------------------------
def test_canales_de_la_norma_y_la_hoja_de_datos():
    # 16 canales del 11 al 26, de 2405 a 2480 MHz, separados 5 MHz
    centros = [radio.centro_15_4(k) for k in range(11, 27)]
    assert centros[0] == 2405 and centros[-1] == 2480 and len(centros) == 16
    assert all(b - a == 5 for a, b in zip(centros, centros[1:]))
    with pytest.raises(ValueError):
        radio.centro_15_4(10)
    assert radio.centro_wifi(1) == 2412 and radio.centro_wifi(13) == 2472 and radio.centro_wifi(14) == 2484


def test_canales_libres_con_wifi_1_6_11():
    # El resultado clásico: 15, 20, 25 y 26 quedan entre los canales WiFi 1, 6 y 11
    assert radio.libres([1, 6, 11]) == [15, 20, 25, 26]
    assert radio.pisados_por(6) == [16, 17, 18, 19]
    # Caso límite: sin WiFi, todos libres; con WiFi cada 20 MHz, ninguno
    assert radio.libres([]) == list(range(11, 27))
    assert radio.libres([1, 5, 9, 13]) == []
    # Más estrecho (HT20) nunca pisa más canales que la máscara de 22 MHz
    for n in range(1, 14):
        assert set(radio.pisados_por(n, radio.ANCHO_WIFI_HT20_MHZ)) <= set(radio.pisados_por(n))


def test_tiempos_de_la_capa_fisica():
    assert radio.OCTETO_US == 32
    assert radio.tiempo_en_aire_us(127) == pytest.approx(4256)
    assert radio.tiempo_en_aire_us(radio.ACK_PSDU) == pytest.approx(352)
    assert radio.espera_ack_us() == pytest.approx(54 * 16)        # 54 símbolos
    assert radio.backoff_medio_us() == pytest.approx(3.5 * 320)
    with pytest.raises(ValueError):
        radio.tiempo_en_aire_us(128)


# --- trama ---------------------------------------------------------------------
def test_informe_zcl_byte_a_byte():
    v = trama.temperatura_a_zcl(23.45)
    assert v == 2345 == 0x0929
    zcl = trama.informe_zcl(0x2A, 0x0000, trama.TIPO_S16, v)
    # control 0x08 (perfil, servidor → cliente), secuencia, comando 0x0A, atributo, tipo 0x29, valor LE
    assert zcl.hex(" ") == "08 2a 0a 00 00 29 29 09"
    assert trama.control_zcl(al_cliente=False, sin_respuesta=True) == 0x10
    assert trama.temperatura_a_zcl(-10) == -1000
    with pytest.raises(ValueError):
        trama.temperatura_a_zcl(400)


def test_desglose_y_carga_maxima():
    d = trama.desglose(bytes(8))
    assert d.psdu == 9 + 8 + 14 + 8 + 8 + 4 + 2 == 53
    assert trama.max_carga_aps() == 82
    assert trama.desglose(bytes(82)).psdu == 127
    with pytest.raises(ValueError):
        trama.desglose(bytes(83))


# --- seguridad -------------------------------------------------------------------
def test_aes128_fips197():
    clave = bytes(range(16))
    claro = bytes.fromhex("00112233445566778899aabbccddeeff")
    assert cifrar_bloque(clave, claro).hex() == "69c4e0d86a7b0430d8cdb78070b4c55a"


def test_codigo_de_instalacion_vectores():
    codigo = bytes.fromhex("83FED3407A939723A5C639B26916D505")
    assert ic.crc16_x25(codigo) == 0xB5C3                       # AN1089, §4.4
    etiqueta = ic.con_crc(codigo)
    assert etiqueta.hex().upper().endswith("C3B5")              # CRC en little endian
    assert ic.clave_de_enlace(etiqueta).hex().upper() == "66B6900981E1EE3CA4206B6B861C02BB"
    corto = ic.con_crc(bytes.fromhex("83FED3407A939723A5C639FF"))
    assert corto.hex().upper().endswith("4C12")
    assert ic.clave_de_enlace(corto).hex().upper() == "58C1828CF7F1C3FE29E7B1024AD84BFA"


def test_codigo_de_instalacion_errores():
    malo = bytearray(ic.con_crc(bytes(16)))
    malo[3] ^= 1
    with pytest.raises(ValueError):
        ic.comprobar(bytes(malo))
    with pytest.raises(ValueError):
        ic.con_crc(bytes(10))


# --- OTA ---------------------------------------------------------------------------
def test_ota_ida_y_vuelta():
    fw = bytes(range(256)) * 40
    archivo = ota.construir(fw, version=0x01010101)
    assert archivo[:4] == bytes.fromhex("1EF1EE0B")              # 0x0BEEF11E en little endian
    assert int.from_bytes(archivo[6:8], "little") == 56
    cab, recuperado = ota.leer(archivo)
    assert recuperado == fw and cab.version == 0x01010101 and cab.tamano == len(archivo)
    assert (cab.fabricante, cab.tipo) == (0x1001, 0x1011)
    roto = bytearray(archivo)
    roto[52] ^= 1                                                # tamaño total alterado
    with pytest.raises(ValueError):
        ota.leer(bytes(roto))
    assert ota.bloques(223) == 1 and ota.bloques(224) == 2


def test_ota_coincide_con_el_48e():
    fuente = (P48E / "src" / "main.cpp").read_text(encoding="utf-8")
    def const(nombre):
        return int(re.search(rf"{nombre}\s*=\s*(0x[0-9A-Fa-f]+)", fuente).group(1), 16)
    archivo = ota.construir(b"x", fabricante=const("FABRICANTE"), tipo=const("TIPO_IMAGEN"),
                            version=const("VERSION_DESCARGADA"))
    cab, _ = ota.leer(archivo)
    # El servidor solo ofrece la imagen si coinciden fabricante y tipo y la versión es mayor
    assert (cab.fabricante, cab.tipo) == (0x1001, 0x1011)
    assert cab.version > const("VERSION_ACTUAL")


# --- converter de Zigbee2MQTT --------------------------------------------------------
def _contador_h():
    h = (P47G / "include" / "contador.h").read_text(encoding="utf-8")
    return {n: int(v, 0) for n, v in re.findall(r"constexpr uint16_t (\w+) = (0x[0-9A-Fa-f]+|\d+);", h)}


NODE = shutil.which("node")


@pytest.mark.skipif(NODE is None, reason="Node.js no está instalado")
def test_converter_sintaxis_y_estructura():
    subprocess.run([NODE, "--check", "libro_contador.mjs"], cwd=Z2M, check=True)
    r = subprocess.run([NODE, "volcar.mjs", "libro_contador.mjs"], cwd=Z2M, check=True,
                       capture_output=True, text=True)
    d = json.loads(r.stdout)
    assert d["zigbeeModel"] == ["LibroContador"] and d["model"] and d["vendor"]
    fuente = (P47G / "src" / "main.cpp").read_text(encoding="utf-8")
    assert '"LibroContador"' in fuente                          # el modelo que anuncia el 47g
    ext = {e["extend"]: e["args"] for e in d["extend"]}
    nombre, cluster = ext["deviceAddCustomCluster"]
    c = _contador_h()
    assert cluster["ID"] == c["CLUSTER_CONTADOR"] == 0xFC10
    attrs = cluster["attributes"]
    assert attrs["pulsos"]["ID"] == c["ATTR_PULSOS"] and attrs["pulsos"]["type"] == 0x23      # uint32
    assert attrs["periodo"]["ID"] == c["ATTR_PERIODO"] and attrs["periodo"]["type"] == 0x21   # uint16
    assert attrs["puestaACero"]["ID"] == c["ATTR_PUESTA_A_CERO"] and attrs["puestaACero"]["type"] == 0x10
    assert (attrs["periodo"]["min"], attrs["periodo"]["max"]) == (c["PERIODO_MIN_S"], c["PERIODO_MAX_S"])
    # cada exposición apunta a un atributo que existe en el cluster
    for clave in ("numeric", "binary"):
        assert ext[clave][0]["cluster"] == nombre


def test_converter_tipos_igual_que_esp_zigbee():
    # Los códigos del simulacro deben ser los de la ZCL que usa el firmware
    cab = next(Path.home().glob(".platformio/packages/framework-arduinoespressif32-libs/esp32c6/include/"
                                "espressif__esp-zigbee-lib/include/zcl/esp_zigbee_zcl_common.h"), None)
    if cab is None:
        pytest.skip("sin las cabeceras de esp-zigbee-lib")
    t = cab.read_text(encoding="utf-8")
    simul = (Z2M / "simulacros" / "zigbee-herdsman.mjs").read_text(encoding="utf-8")
    for zcl, esp in (("BOOLEAN", "BOOL"), ("UINT16", "U16"), ("UINT32", "U32"), ("INT16", "S16")):
        v_esp = int(re.search(rf"ESP_ZB_ZCL_ATTR_TYPE_{esp}\s*=\s*(0x[0-9a-fA-F]+)", t).group(1), 16)
        v_sim = int(re.search(rf"\b{zcl}: (0x[0-9a-fA-F]+)", simul).group(1), 16)
        assert v_esp == v_sim


# --- mapa de la red ---------------------------------------------------------------------
SALIDA_48A = """\
MAPA canal 25 PAN 0x1a2b
ENLACE;0x0000;0x4f3a;router;210;-48
ENLACE;0x0000;0x91c2;final;160;-71
ENLACE;0x4f3a;0x0000;coordinador;205
ENLACE;0x4f3a;0x77e0;final;95
basura que no es un enlace
"""


def test_mapa_desde_la_salida_del_48a(tmp_path):
    m = mapa.leer(SALIDA_48A)
    assert m.tipos["0x4f3a"] == "router" and m.tipos["0x77e0"] == "final"
    enl = m.enlaces()
    assert enl[("0x0000", "0x4f3a")] == (210, 205)               # los dos sentidos
    assert enl[("0x4f3a", "0x77e0")] == (95, None)
    assert m.peor_enlace() == (("0x4f3a", "0x77e0"), 95)
    dot = mapa.a_dot(m)
    assert dot.startswith("graph zigbee {") and '"0x0000" -- "0x4f3a" [label="210/205"]' in dot
    png = tmp_path / "mapa.png"
    mapa.dibujar(m, str(png))
    assert png.stat().st_size > 1000
