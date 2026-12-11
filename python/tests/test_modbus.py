"""Pruebas de Modbus (capítulos 54 y 55).

1. CRC-16/MODBUS con vectores conocidos: el «123456789» del catálogo
   RevEng (0x4B37), el ejemplo de la especificación serie (0x1241 se
   envía como 41 12) y la trama de ejemplo del manual del SDM120.
2. Las PDU de ejemplo de Modbus Application Protocol V1.1b3 se
   analizan con los valores del documento (funciones 01-06, 15, 16,
   23 y la excepción 0x81).
3. El decodificador de trazas separa las tramas por los silencios de
   3,5 caracteres y marca los huecos de más de 1,5.
4. pymodbus: el maestro del libro lee los esclavos simulados por TCP
   en localhost; una escritura fuera de límites da la excepción 03.
5. La pasarela TCP → RTU en Python, de punta a punta: cliente →
   pasarela → bus RTU simulado; y la unidad que no existe da 0x0B.
6. modbus_trama.h (proyecto 55c), compilado con g++, da los mismos
   bytes que pasarela.py con las mismas tramas.
"""
from __future__ import annotations

import asyncio
import shutil
import socket
import subprocess
import sys
import threading
import time
from pathlib import Path

import pytest

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI.parent))

from decodificadores import (DECODIFICADORES, DecodificadorModbusRTU,  # noqa: E402
                             analizar_adu, anadir_crc, crc16_modbus,
                             senal_modbus_rtu, tiempos_rtu)
from decodificadores.modbus_rtu import describir_pdu, trama_rtu  # noqa: E402
from modbus import mapas, pasarela  # noqa: E402

pymodbus = pytest.importorskip("pymodbus")
from pymodbus.client import ModbusTcpClient  # noqa: E402

from modbus import cliente, esclavo_simulado  # noqa: E402

PROY = AQUI.parent.parent / "proyectos"
H = bytes.fromhex

# PDU de ejemplo de la especificación (V1.1b3, apartados 6.1 a 6.17)
EJEMPLOS = {
    0x01: ("01 0013 0013", "01 03 CD6B05"),
    0x02: ("02 00C4 0016", "02 03 ACDB35"),
    0x03: ("03 006B 0003", "03 06 022B 0000 0064"),
    0x04: ("04 0008 0001", "04 02 000A"),
    0x05: ("05 00AC FF00", "05 00AC FF00"),
    0x06: ("06 0001 0003", "06 0001 0003"),
    0x0F: ("0F 0013 000A 02 CD01", "0F 0013 000A"),
    0x10: ("10 0001 0002 04 000A 0102", "10 0001 0002"),
    0x17: ("17 0003 0006 000E 0003 06 00FF 00FF 00FF",
           "17 0C 00FE 0ACD 0001 0003 000D 00FF"),
}


def hx(s: str) -> bytes:
    return H(s.replace(" ", ""))


# ---------------------------------------------------------------- 1

def test_crc_vectores_conocidos():
    assert crc16_modbus(b"123456789") == 0x4B37          # RevEng
    assert anadir_crc(H("0207"))[-2:] == H("4112")       # Serial Line
    # SDM120 Modbus Protocol V2.4, apartado 2.1
    assert anadir_crc(H("010400000002")) == H("010400000002" "71CB")
    assert crc16_modbus(H("01040443663334" "1B38")) == 0


def test_crc_igual_que_pymodbus():
    from pymodbus.framer import FramerRTU
    for datos in (b"123456789", H("1103006B0003"), bytes(range(200))):
        c = FramerRTU.compute_CRC(datos)       # pymodbus: bytes al revés
        assert ((c & 0xFF) << 8 | c >> 8) == crc16_modbus(datos)


def test_tiempos_rtu():
    tc, t15, t35 = tiempos_rtu(9600)
    assert tc == pytest.approx(11 / 9600)
    assert t35 == pytest.approx(3.5 * 11 / 9600)       # ≈ 4,01 ms
    assert tiempos_rtu(115200)[1:] == (750e-6, 1750e-6)


# ---------------------------------------------------------------- 2

@pytest.mark.parametrize("fc", sorted(EJEMPLOS))
def test_ejemplos_de_la_especificacion(fc):
    pet, resp = (hx(x) for x in EJEMPLOS[fc])
    dp = describir_pdu(pet, respuesta=False)
    dr = describir_pdu(resp, respuesta=True)
    assert "error" not in dp and "error" not in dr
    assert dp["funcion"] == dr["funcion"] == fc
    if fc == 0x03:
        assert (dp["direccion"], dp["cantidad"]) == (107, 3)  # 108-110
        assert dr["registros"] == [555, 0, 100]
    if fc == 0x01:
        assert dr["bits"][:19] == [1, 0, 1, 1, 0, 0, 1, 1,
                                   1, 1, 0, 1, 0, 1, 1, 0,
                                   1, 0, 1]
    if fc == 0x10:
        assert dp["valores"] == [0x000A, 0x0102]
    if fc == 0x17:
        assert dp["lectura"] == (3, 6) and dp["escritura"] == (14, 3)
        assert dr["registros"][0] == 0x00FE


def test_deduce_peticion_o_respuesta():
    for fc in (0x03, 0x04, 0x10):
        pet, resp = (hx(x) for x in EJEMPLOS[fc])
        assert describir_pdu(pet)["respuesta"] is False
        assert describir_pdu(resp)["respuesta"] is True


def test_excepcion_de_la_especificacion():
    d = analizar_adu(trama_rtu(0x0A, H("8102")))
    assert d["crc_ok"] and d["excepcion"] == 2
    assert d["texto"] == "ILLEGAL DATA ADDRESS"


def test_trama_sdm120_del_manual():
    d = analizar_adu(H("01040443663334" "1B38"), respuesta=True)
    regs = d["registros"]
    assert mapas.de_registros(mapas.SDM120[0], regs) == \
        pytest.approx(230.2, abs=1e-3)


def test_crc_malo_y_cantidad_fuera_de_limites():
    t = bytearray(trama_rtu(1, hx("03 0000 000A")))
    t[3] ^= 0x01
    assert analizar_adu(bytes(t))["error"] == "CRC incorrecto"
    d = describir_pdu(hx("03 0000 007E"), respuesta=False)   # 126 > 125
    assert "error" in d


# ---------------------------------------------------------------- 3

def _tramas():
    return [trama_rtu(0x11, hx(EJEMPLOS[3][0])),
            trama_rtu(0x11, hx(EJEMPLOS[3][1])),
            trama_rtu(0x00, hx(EJEMPLOS[6][0])),        # difusión
            trama_rtu(0x05, hx(EJEMPLOS[0x10][0])),
            trama_rtu(0x05, hx(EJEMPLOS[0x10][1]))]


@pytest.mark.parametrize("baudios", [9600, 19200, 115200])
def test_decodificador_de_traza(baudios):
    tr = _tramas()
    traza = senal_modbus_rtu(tr, baudios, fs=baudios * 8)
    ev = DecodificadorModbusRTU(baudios).decodificar(traza)
    tramas = [e for e in ev if e.tipo == "trama"]
    assert [bytes.fromhex(e.extra["adu"]) for e in tramas] == tr
    assert not [e for e in ev if e.error]
    sentidos = [e.extra["respuesta"] for e in tramas]
    assert sentidos == [False, True, False, False, True]
    assert tramas[1].extra["registros"] == [555, 0, 100]


def test_hueco_de_mas_de_t15_se_marca():
    tr = _tramas()[:2]
    traza = senal_modbus_rtu(tr, 9600, fs=9600 * 8, huecos={(1, 4): 2.5})
    ev = DecodificadorModbusRTU(9600).decodificar(traza)
    assert "hueco" in ev[1].error and "t1,5" in ev[1].error
    assert ev[0].error is None


def test_hueco_de_mas_de_t35_parte_la_trama():
    tr = _tramas()[:1]
    traza = senal_modbus_rtu(tr, 9600, fs=9600 * 8, huecos={(0, 3): 4.0})
    ev = [e for e in DecodificadorModbusRTU(9600).decodificar(traza)
          if e.tipo == "trama"]
    assert len(ev) == 2 and all(e.error for e in ev)


def test_paridad_mala_se_ve():
    traza = senal_modbus_rtu(_tramas()[:1], 9600, fs=9600 * 8)
    ev = DecodificadorModbusRTU(9600, paridad="impar").decodificar(traza)
    assert any(e.error == "paridad mala" for e in ev)


def test_registrado_en_la_linea_de_ordenes():
    assert DECODIFICADORES["modbus"] is DecodificadorModbusRTU


# ---------------------------------------------------- 4 y 5: pymodbus

def _puerto_libre() -> int:
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    p = s.getsockname()[1]
    s.close()
    return p


class Fondo:
    """Un bucle asyncio en un hilo, para los servidores de la prueba."""

    def __init__(self):
        self.bucle = asyncio.new_event_loop()
        self.hilo = threading.Thread(target=self.bucle.run_forever,
                                     daemon=True)
        self.hilo.start()

    def lanzar(self, corrutina):
        return asyncio.run_coroutine_threadsafe(corrutina, self.bucle)

    def parar(self):
        self.bucle.call_soon_threadsafe(self.bucle.stop)


def _esperar_puerto(p: int, plazo: float = 5.0) -> None:
    t0 = time.time()
    while time.time() - t0 < plazo:
        try:
            socket.create_connection(("127.0.0.1", p), 0.2).close()
            return
        except OSError:
            time.sleep(0.05)
    raise TimeoutError(p)


@pytest.fixture(scope="module")
def bus():
    """Esclavos simulados por Modbus TCP y por RTU dentro de TCP, y la
    pasarela del libro entre un puerto TCP y el bus RTU."""
    f = Fondo()
    p_tcp, p_rtu, p_pas = _puerto_libre(), _puerto_libre(), _puerto_libre()

    async def crear(p, rtu):          # pymodbus los crea dentro del bucle
        return esclavo_simulado.servidor_tcp(p, rtu=rtu)

    srv_tcp = f.lanzar(crear(p_tcp, False)).result(5)
    srv_rtu = f.lanzar(crear(p_rtu, True)).result(5)
    f.lanzar(srv_tcp.serve_forever())
    f.lanzar(srv_rtu.serve_forever())
    _esperar_puerto(p_tcp)
    _esperar_puerto(p_rtu)
    gw = pasarela.Pasarela(pasarela.EnlaceRtuTcp("127.0.0.1", p_rtu), 0.3)
    srv_gw = f.lanzar(gw.servir("127.0.0.1", p_pas)).result(5)
    _esperar_puerto(p_pas)
    yield {"tcp": p_tcp, "rtu": p_rtu, "pasarela": p_pas, "gw": gw}
    srv_gw.close()
    f.lanzar(srv_tcp.shutdown()).result(5)
    f.lanzar(srv_rtu.shutdown()).result(5)
    f.parar()


def _cliente(p):
    c = ModbusTcpClient("127.0.0.1", port=p, timeout=1, retries=0)
    assert c.connect()
    return c


def test_cliente_lee_los_medidores_por_tcp(bus):
    c = _cliente(bus["tcp"])
    sdm = cliente.leer(c, mapas.SDM120, 1)
    pz = cliente.leer(c, mapas.PZEM004T, 2)
    c.close()
    for k, v in esclavo_simulado.VALORES_SDM120.items():
        assert sdm[k] == pytest.approx(v, rel=1e-6)
    for k, v in esclavo_simulado.VALORES_PZEM.items():
        assert pz[k] == pytest.approx(v, abs=1e-6)


def test_cliente_escribe_en_el_esp32(bus):
    c = _cliente(bus["tcp"])
    cliente.poner_rele(c, 10, 0, True)
    cliente.poner_periodo(c, 10, 250)
    d = cliente.leer(c, mapas.ESP32_ESCLAVO, 10)
    assert d["rele1"] == 1 and d["periodo_ms"] == 250
    assert d["temperatura"] == pytest.approx(23.4)
    with pytest.raises(cliente.ErrorModbus, match="exception_code=3"):
        cliente.poner_periodo(c, 10, 50)             # < 100 ms
    assert cliente.leer(c, mapas.ESP32_ESCLAVO, 10)["periodo_ms"] == 250
    rr = c.read_input_registers(0x0100, count=1, device_id=10)
    assert rr.isError() and rr.exception_code == 2   # dirección ilegal
    c.close()


def test_pasarela_de_punta_a_punta(bus):
    c = _cliente(bus["pasarela"])
    sdm = cliente.leer(c, mapas.SDM120, 1)
    assert sdm["tension"] == pytest.approx(230.5)
    cliente.poner_rele(c, 10, 1, True)
    assert cliente.leer(c, mapas.ESP32_ESCLAVO, 10)["rele2"] == 1
    rr = c.read_input_registers(0, count=1, device_id=33)  # no existe
    assert rr.isError() and rr.exception_code == 0x0B
    c.close()
    assert bus["gw"].atendidas > 10


def test_pasarela_con_dos_clientes_a_la_vez(bus):
    errores = []

    def trabajo(esclavo, mapa):
        try:
            c = _cliente(bus["pasarela"])
            for _ in range(5):
                cliente.leer(c, mapa, esclavo)
            c.close()
        except Exception as e:  # noqa: BLE001
            errores.append(e)

    hs = [threading.Thread(target=trabajo, args=a)
          for a in ((1, mapas.SDM120), (2, mapas.PZEM004T))]
    for h in hs:
        h.start()
    for h in hs:
        h.join(20)
    assert not errores


# ------------------------------------------------- 6: Python frente a C++

PETICION = H("0001 0000 0006 0A 03 0000 0002".replace(" ", ""))


def test_pasarela_python_con_tramas_conocidas():
    tid, uid, rtu = pasarela.mbap_a_rtu(PETICION)
    assert (tid, uid) == (1, 10) and rtu[:6] == H("0A0300000002")
    resp_rtu = trama_rtu(10, H("0304") + H("03E80064"))
    out = pasarela.respuesta_de_pasarela(PETICION, resp_rtu)
    assert out == H("0001000000070A030403E80064")
    assert pasarela.respuesta_de_pasarela(PETICION, None) == \
        H("0001000000030A830B")
    malo = bytearray(resp_rtu)
    malo[-1] ^= 1
    assert pasarela.respuesta_de_pasarela(PETICION, bytes(malo))[-1] == 0x0B
    con_uid_0 = bytearray(PETICION)
    con_uid_0[6] = 0xF8
    assert pasarela.respuesta_de_pasarela(bytes(con_uid_0), None)[-1] == 0x0A
    with pytest.raises(pasarela.TramaMala):
        pasarela.mbap_a_rtu(PETICION[:-1])


def _casos_cpp():
    """(orden, argumentos, lo que debe salir según pasarela.py)."""
    casos = []
    for fc, (pet, resp) in sorted(EJEMPLOS.items()):
        pdu_p, pdu_r = hx(pet), hx(resp)
        tcp = bytes([0x12, fc, 0, 0, 0, len(pdu_p) + 1, 0x11]) + pdu_p
        rtu_r = trama_rtu(0x11, pdu_r)
        casos.append(("R", tcp.hex(), pasarela.mbap_a_rtu(tcp)[2].hex()))
        casos.append(("P", tcp.hex() + " " + rtu_r.hex(),
                      pasarela.respuesta_de_pasarela(tcp, rtu_r).hex()))
        casos.append(("P", tcp.hex() + " -",
                      pasarela.respuesta_de_pasarela(tcp, None).hex()))
        casos.append(("L", rtu_r[:3].hex(),
                      str(pasarela.longitud_respuesta(rtu_r[:3]))))
        assert pasarela.longitud_respuesta(rtu_r[:3]) == len(rtu_r)
    casos.append(("C", b"123456789".hex(), "4b37"))
    malo = bytearray(PETICION)
    malo[3] = 1                                     # protocolo ≠ 0
    casos.append(("R", bytes(malo).hex(), "error"))
    return casos


def test_cpp_igual_que_python(tmp_path):
    gpp = shutil.which("g++")
    if gpp is None:
        pytest.skip("no hay g++ en este PC")
    exe = tmp_path / "arnes"
    subprocess.run([gpp, "-std=c++17", "-I",
                    str(PROY / "55c-pasarela-rtu-tcp" / "include"),
                    str(AQUI / "arnes_pasarela.cpp"), "-o", str(exe)],
                   check=True)
    casos = _casos_cpp()
    entrada = "".join(f"{o} {a}\n" for o, a, _ in casos)
    r = subprocess.run([str(exe)], input=entrada.encode(),
                       capture_output=True, check=True)
    assert r.stdout.decode().split() == [esp for _, _, esp in casos]
