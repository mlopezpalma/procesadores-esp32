"""Pruebas del paquete gps (capítulo 23).

Las frases NMEA son ejemplos reales publicados en la documentación de
NMEA 0183 más difundida (GGA, RMC, VTG y GSV de un receptor GPS de
1994) y de la documentación de u-blox. Se
comprueba la suma de control, la lectura de los campos, la distancia
haversine frente a valores conocidos y las tramas UBX.

Se ejecutan con:  python -m pytest -q tests
"""
from __future__ import annotations

import math
import sys
from datetime import datetime, timezone
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from gps import (checksum, distancia_haversine, frase_valida,  # noqa: E402
                 geovalla, leer_frase, poner_checksum, rumbo_inicial)
from gps.__main__ import main as cli  # noqa: E402
from gps.gpx import escribir_gpx, leer_gpx  # noqa: E402
from gps.lector import registrar  # noqa: E402
from gps.nmea import Acumulador, Fijo  # noqa: E402
from gps.ubx import cfg_rate, comprobar, fletcher8, trama_ubx  # noqa: E402

GGA = "$GPGGA,123519,4807.038,N,01131.000,E,1,08,0.9,545.4,M,46.9,M,,*47"
RMC = "$GPRMC,123519,A,4807.038,N,01131.000,E,022.4,084.4,230394,003.1,W*6A"
VTG = "$GPVTG,054.7,T,034.4,M,005.5,N,010.2,K*48"
GSV = "$GPGSV,2,1,08,01,40,083,46,02,17,308,41,12,07,344,39,14,22,228,45*75"
# RMC de un receptor multiconstelación (GN) sin fijo, y GGA de ejemplo de
# la especificación de protocolo de u-blox (receptores M8)
GN_RMC_V = "$GNRMC,,V,,,,,,,,,,N*4D"
UB_GGA = "$GPGGA,092725.00,4717.11399,N,00833.91590,E,1,08,1.01,499.6,M,48.0,M,,*5B"


@pytest.mark.parametrize("frase", [GGA, RMC, VTG, GSV, GN_RMC_V, UB_GGA])
def test_checksum_de_frases_reales(frase):
    assert frase_valida(frase)
    assert f"{checksum(frase):02X}" == frase[-2:]


def test_checksum_detecta_un_caracter_cambiado():
    mala = GGA.replace("4807.038", "4807.039")
    assert not frase_valida(mala)
    assert leer_frase(mala) is None


def test_checksum_no_detecta_dos_errores_que_se_anulan():
    # XOR: cambiar '0'->'1' (bit 0) en dos sitios deja la suma igual.
    # Es la debilidad que el capítulo explica.
    doble = GGA.replace("545.4", "545.5").replace("46.9", "46.8")
    assert checksum(doble) == checksum(GGA)


def test_poner_checksum_ida_y_vuelta():
    cuerpo = GGA[1:GGA.index("*")]
    assert poner_checksum(cuerpo) == GGA
    assert frase_valida(poner_checksum("PUBX,40,GSV,0,0,0,0"))


def test_frases_sin_suma_o_cortadas():
    assert not frase_valida("$GPGGA,123519,4807.038,N")
    assert not frase_valida("GPGGA*47")
    assert not frase_valida("$GPGGA,1*ZZ")


def test_gga_campos():
    m = leer_frase(GGA)
    assert m.sentence_type == "GGA"
    assert m.latitude == pytest.approx(48 + 7.038 / 60)
    assert m.longitude == pytest.approx(11 + 31.0 / 60)
    assert int(m.gps_qual) == 1 and int(m.num_sats) == 8
    assert float(m.horizontal_dil) == 0.9
    assert float(m.altitude) == 545.4 and float(m.geo_sep) == 46.9


def test_rmc_campos_y_hemisferios():
    m = leer_frase(RMC)
    assert m.status == "A"
    assert float(m.spd_over_grnd) == 22.4
    assert float(m.true_course) == 84.4
    assert m.datestamp.isoformat() == "1994-03-23"
    sur_oeste = poner_checksum("GPRMC,123519,A,4807.038,S,01131.000,W,0,0,230394,,")
    m2 = leer_frase(sur_oeste)
    assert m2.latitude < 0 and m2.longitude < 0


def test_vtg_y_gsv():
    v = leer_frase(VTG)
    assert float(v.spd_over_grnd_kmph) == 10.2
    assert float(v.spd_over_grnd_kts) * 1.852 == pytest.approx(10.2, abs=0.05)
    g = leer_frase(GSV)
    assert int(g.num_messages) == 2 and int(g.num_sv_in_view) == 8
    assert g.sv_prn_num_1 == "01" and int(g.snr_1) == 46


def test_acumulador_une_gga_y_rmc():
    acu = Acumulador()
    assert acu.anadir(GGA) is None
    f = acu.anadir(RMC)
    assert isinstance(f, Fijo)
    assert f.hora == datetime(1994, 3, 23, 12, 35, 19, tzinfo=timezone.utc)
    assert f.velocidad_kmh == pytest.approx(22.4 * 1.852)
    assert f.satelites == 8 and f.alt == 545.4


def test_acumulador_ignora_rmc_sin_fijo():
    acu = Acumulador()
    assert acu.anadir(GN_RMC_V) is None


# --- Distancia haversine frente a valores conocidos ---------------
R = 6_371_000.0
aprox = pytest.approx


def test_un_grado_de_meridiano():
    # En la esfera, 1° de latitud son π·R/180 metros exactos
    d = distancia_haversine(40, 3, 41, 3)
    assert d == aprox(math.pi * R / 180)


def test_cuarto_de_ecuador():
    assert distancia_haversine(0, 0, 0, 90) == aprox(math.pi * R / 2)


def test_antipodas_sin_error_de_dominio():
    d = distancia_haversine(10, 20, -10, -160)
    assert d == aprox(math.pi * R)


def test_lands_end_john_o_groats():
    # Ejemplo de Movable Type Scripts (R = 6371 km):
    # 968,9 km y rumbo inicial 009°07′11″
    la1, lo1 = 50 + 3 / 60 + 59 / 3600, -(5 + 42 / 60 + 53 / 3600)
    la2, lo2 = 58 + 38 / 60 + 38 / 3600, -(3 + 4 / 60 + 12 / 3600)
    d = distancia_haversine(la1, lo1, la2, lo2)
    assert d / 1000 == aprox(968.9, abs=0.1)
    rumbo = rumbo_inicial(la1, lo1, la2, lo2)
    assert rumbo == aprox(9 + 7 / 60 + 11 / 3600, abs=0.01)


def test_madrid_barcelona_como_cap23():
    d = distancia_haversine(40.4169, -3.7035, 41.3870, 2.1700)
    assert 504_000 < d < 506_000


def test_rumbos_cardinales():
    assert rumbo_inicial(0, 0, 1, 0) == pytest.approx(0)
    assert rumbo_inicial(0, 0, 0, 1) == pytest.approx(90)
    assert rumbo_inicial(0, 0, -1, 0) == pytest.approx(180)
    assert rumbo_inicial(0, 0, 0, -1) == pytest.approx(270)


def test_geovalla_con_histeresis():
    centro = (41.0, 2.0)
    m = 1 / 111_195              # grados por metro en latitud
    ruta = [(41 + k * m, 2.0) for k in (0, 40, 52, 49, 53, 56, 60, 52, 49, 30)]
    # 52 y 53 m no disparan (histéresis de 5 m); sale a 56 y vuelve a 49
    assert geovalla(ruta, centro, 50, 5) == [(5, "salida"), (8, "entrada")]
    assert geovalla(ruta, centro, 50, 0) == [(2, "salida"), (3, "entrada"),
                                            (4, "salida"), (8, "entrada")]


# --- UBX ---------------------------------------------------------------
def test_ubx_cfg_rate_5_hz_trama_conocida():
    # Trama UBX-CFG-RATE de 200 ms tal como la genera u-center
    assert cfg_rate(5).hex(" ").upper() == "B5 62 06 08 06 00 C8 00 01 00 01 00 DE 6A"
    assert cfg_rate(10)[-2:] == bytes([0x7A, 0x12])


def test_ubx_comprobar_y_corromper():
    t = trama_ubx(0x06, 0x01, bytes([0xF0, 0x03, 0x00]))
    assert comprobar(t)
    mala = bytearray(t)
    mala[7] ^= 0x01
    assert not comprobar(bytes(mala))
    assert fletcher8(b"") == b"\x00\x00"


# --- GPX, lector y mapa -----------------------------------------------
def test_registrar_gpx_ida_y_vuelta(tmp_path):
    lineas = ["basura", GSV, GGA, VTG, RMC, GN_RMC_V]
    ruta = tmp_path / "r.gpx"
    fijos = registrar(lineas, gpx=ruta, csv_ruta=tmp_path / "r.csv", eco=None)
    assert len(fijos) == 1
    pts = leer_gpx(ruta)
    assert pts[0]["lat"] == pytest.approx(48.1173, abs=1e-6)
    assert pts[0]["hora"].year == 1994
    assert (tmp_path / "r.csv").read_text().count("\n") == 2


def test_cli_archivo_y_mapa(tmp_path, capsys):
    nm = tmp_path / "c.nmea"
    nm.write_text("\n".join([GGA, RMC, GGA.replace("*47", "*00")]) + "\n")
    gpx = tmp_path / "c.gpx"
    assert cli(["archivo", str(nm), "--gpx", str(gpx)]) == 0
    assert "1 fijos; 1 frases con suma errónea" in capsys.readouterr().out
    # Una ruta de dos puntos para el mapa
    escribir_gpx(gpx, [Fijo(41.0, 2.0), Fijo(41.001, 2.001)])
    html = tmp_path / "m.html"
    assert cli(["mapa", str(gpx), "--html", str(html)]) == 0
    assert html.exists() and "leaflet" in html.read_text().lower()
