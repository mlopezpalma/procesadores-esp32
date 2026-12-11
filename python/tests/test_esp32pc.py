"""Pruebas de la biblioteca esp32pc (capítulo 57), un transporte cada
una, contra el ESP32 simulado: pseudoterminal para la serie,
Mosquitto local para MQTT, y servidores UDP, HTTP, WebSocket y CoAP
en 127.0.0.1. BLE, con clases falsas que imitan a bleak.
"""
from __future__ import annotations

import asyncio
import csv
import socket
import sys
import time
from pathlib import Path
from types import SimpleNamespace

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from esp32pc import Medida, Orden, conectar, simulado, tramas  # noqa
from esp32pc.__main__ import main as cli  # noqa: E402
from esp32pc.grafica import SerieTemporal, dibujar_csv  # noqa: E402
from esp32pc.registro import RegistroCsv, leer  # noqa: E402
from mqtt import broker_local  # noqa: E402

REPO = Path(__file__).resolve().parents[2]
pty_disponible = pytest.mark.skipif(sys.platform == "win32",
                                    reason="pty solo en Linux/macOS")


# ---------------------------------------------------------- tramas
def test_crc_de_referencia_igual_que_10b():
    assert tramas.crc16(b"123456789") == 0x29B1


def test_trama_ida_y_vuelta():
    m = Medida(123456, 24.37, True)
    t = tramas.trama(7, tramas.datos_medida(m))
    assert t[0] == 0x7E and t[1] == 8 and t[2] == 7 and len(t) == 13
    [(sec, datos)] = tramas.Desentramador().anadir(t)
    r = tramas.medida(datos)
    assert (sec, r.t_ms, r.temp, r.led) == (7, 123456, 24.37, True)


def test_desentramador_resincroniza():
    buena = tramas.trama(1, tramas.datos_orden(Orden("led", 1)))
    mala = bytearray(buena)
    mala[5] ^= 0x01                       # un bit cambiado
    # texto del arranque con un 0x7E falso, trama mala y trama buena,
    # entregado de byte en byte
    flujo = b"ets Jun  8 2016~\x05boot\r\n" + bytes(mala) + buena
    d = tramas.Desentramador()
    buenas = [x for b in flujo for x in d.anadir(bytes([b]))]
    assert buenas == [(1, buena[3:-2])]
    assert d.descartadas >= 2


def test_inicio_dentro_de_los_datos():
    # 0x7E como dato: la longitud manda, no hace falta escaparlo
    t = tramas.trama(0x7E, bytes([0x7E] * 5))
    esperado = [(0x7E, bytes([0x7E]) * 5)]
    assert tramas.Desentramador().anadir(t) == esperado


def test_respuestas_de_error():
    r = tramas.respuesta(tramas.datos_respuesta(2, 1, 3))
    assert not r.ok and "periodo 3" in r.texto


def test_cuerpo_demasiado_largo():
    with pytest.raises(ValueError):
        tramas.trama(0, bytes(33))


# --------------------------------------------------------- mensajes
def test_medida_json_de_57b_y_de_41b():
    a = Medida.de_json('{"id":"a1","t_ms":5,"temp":21.5,"led":1}')
    b = Medida.de_json('{"placa":"p","uptime_s":3,"temperatura":20}')
    assert (a.id, a.t_ms, a.temp, a.led) == ("a1", 5, 21.5, True)
    assert (b.id, b.t_ms, b.temp, b.led) == ("p", 3000, 20.0, False)
    with pytest.raises(ValueError):
        Medida.de_json("[1, 2]")


def test_orden_valida_limites():
    assert Orden.de_texto("LED 1").texto() == "led 1"
    for mala in ("led 2", "periodo 10", "motor 1", "led"):
        with pytest.raises(ValueError):
            Orden.de_texto(mala)


# ------------------------------------------------------------ serie
@pty_disponible
def test_serie_medidas_y_ordenes_por_pty():
    with simulado.SerieSimulada(basura=b"rst:0x1 boot\r\n",
                                error_cada=4) as placa:
        with conectar(f"serie:{placa.nombre}") as t:
            medidas = [t.siguiente(2) for _ in range(6)]
            assert all(m is not None and m.origen == "serie"
                       for m in medidas)
            assert 20 < medidas[0].temp < 30
            r = t.enviar(Orden("led", 1))
            assert r.ok and r.texto == "ok led 1" and placa.placa.led
            r = t.enviar(Orden("periodo", 500))
            assert r.ok and placa.placa.periodo_ms == 500
            # las tramas estropeadas se descartaron, no se colaron
            assert t.desentramador.descartadas >= 1


@pty_disponible
def test_serie_sin_respuesta_agota_reintentos(monkeypatch):
    with simulado.SerieSimulada() as placa:
        monkeypatch.setattr(placa, "_escribir", lambda *a: None)
        with conectar(f"serie:{placa.nombre}",
                      plazo_respuesta=0.1) as t:
            with pytest.raises(TimeoutError):
                t.enviar(Orden("led", 0))


# ------------------------------------------------------------- MQTT
requiere_mosquitto = pytest.mark.skipif(
    not broker_local.disponible(), reason="Mosquitto no instalado")


@requiere_mosquitto
def test_mqtt_medidas_orden_y_last_will():
    with broker_local.BrokerLocal() as b:
        placa = simulado.MqttSimulada("127.0.0.1", b.puerto).arrancar()
        url = f"mqtt://127.0.0.1:{b.puerto}/{placa.placa.id}"
        with conectar(url) as t:
            m = t.siguiente(5)
            assert m is not None and m.id == placa.placa.id
            r = t.enviar(Orden("led", 1))
            assert r.ok and r.texto == "ok led 1"
            assert t.enviar(Orden("periodo", 500)).ok
            assert placa.placa.periodo_ms == 500
            placa.parar(limpio=False)          # «se va la luz»
            fin = time.monotonic() + 30        # 1,5 × keepalive
            while time.monotonic() < fin and \
                    t.estados.get(placa.placa.id) != "offline":
                time.sleep(0.2)
            assert t.estados[placa.placa.id] == "offline"


@requiere_mosquitto
def test_mqtt_comodin_no_puede_ordenar():
    with broker_local.BrokerLocal() as b:
        with simulado.MqttSimulada("127.0.0.1", b.puerto):
            with conectar(f"mqtt://127.0.0.1:{b.puerto}/+") as t:
                assert t.siguiente(5) is not None
                with pytest.raises(ValueError):
                    t.enviar(Orden("led", 1))


# -------------------------------------------------------------- UDP
def test_udp_datagramas():
    with conectar("udp://127.0.0.1:0") as t:
        with simulado.UdpSimulada(t.puerto):
            ms = [t.siguiente(2) for _ in range(5)]
    assert all(m is not None for m in ms)
    assert [m.t_ms for m in ms] == sorted(m.t_ms for m in ms)
    with pytest.raises(NotImplementedError):
        t.enviar(Orden("led", 1))


def test_udp_cuenta_desorden():
    with conectar("udp://127.0.0.1:0") as t:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        for t_ms in (100, 300, 200):          # el 200 llega tarde
            s.sendto(f'{{"id":"x","t_ms":{t_ms},"temp":1}}'.encode(),
                     ("127.0.0.1", t.puerto))
        for _ in range(3):
            assert t.siguiente(2) is not None
        assert t.desordenadas == 1


# ------------------------------------------------------------- HTTP
def test_http_sondeo_y_ordenes():
    with simulado.HttpSimulada() as srv:
        url = f"http://127.0.0.1:{srv.puerto}"
        with conectar(url, periodo=0.05) as t:
            assert t.siguiente(3).temp is not None
            assert t.enviar(Orden("led", 1)).texto == "ok led 1"
        assert srv.placa.led
        assert cli(["orden", url, "periodo 250"]) == 0
        assert srv.placa.periodo_ms == 250


# -------------------------------------------------------- WebSocket
def test_websocket_como_41b():
    with simulado.WsSimulada() as srv:
        with conectar(f"ws://127.0.0.1:{srv.puerto}/ws") as t:
            m = t.siguiente(3)
            assert m is not None and m.origen == "ws"
            t.enviar(Orden("led", 1))
            fin = time.monotonic() + 3
            while not srv.placa.led and time.monotonic() < fin:
                time.sleep(0.05)
        assert srv.placa.led


# ------------------------------------------------------------- CoAP
def test_coap_como_49d():
    with simulado.CoapSimulada() as srv:
        with conectar(f"coap://127.0.0.1:{srv.puerto}",
                      periodo=0.1) as t:
            assert 20 < t.siguiente(5).temp < 30
            assert t.enviar(Orden("led", 1)).ok
        assert srv.placa.led


# -------------------------------------------------------------- BLE
class ClienteBleFalso:
    """Imita a BleakClient con el periférico 45b."""

    def __init__(self, disp):
        self.disp, self.escrito = disp, None

    async def connect(self):
        return True

    async def start_notify(self, car, funcion):
        async def notificar():
            for v in (2150, 2160, 2170):       # 21,50 °C...
                await asyncio.sleep(0.01)
                funcion(car, bytearray(v.to_bytes(2, "little")))
        asyncio.get_running_loop().create_task(notificar())

    async def write_gatt_char(self, car, datos, response):
        assert response is True
        self.escrito = (car, bytes(datos))

    async def disconnect(self):
        return True


class EscanerBleFalso:
    @staticmethod
    async def find_device_by_filter(filtro, timeout):
        from ble import gatt
        d = SimpleNamespace(address="24:6F:28:00:00:45")
        a = SimpleNamespace(service_uuids=[gatt.SERVICIO_FABRICA])
        return d if filtro(d, a) else None


def test_ble_con_clases_falsas():
    from ble import gatt
    t = conectar("ble:auto", escaner=EscanerBleFalso,
                 cliente=ClienteBleFalso)
    with t:
        temps = [t.siguiente(2).temp for _ in range(3)]
        assert temps == [21.5, 21.6, 21.7]
        assert t.enviar(Orden("led", 1)).ok
        assert t.c.escrito == (gatt.CAR_LED, b"\x01")


# ------------------------------------------------- registro y gráfica
def test_registro_csv_y_figura(tmp_path):
    ruta = tmp_path / "datos.csv"
    with RegistroCsv(ruta, cada=2) as r:
        for k in range(5):
            r.anotar(Medida(k * 100, 20 + k, k % 2 == 0, "p", "serie",
                            1_700_000_000 + k))
    filas = list(csv.reader(open(ruta, newline="", encoding="utf-8")))
    assert filas[0] == ["t_pc", "origen", "id", "t_ms", "temp", "led"]
    assert len(filas) == 6
    leidas = leer(ruta)
    assert [m.temp for m in leidas] == [20, 21, 22, 23, 24]
    assert leidas[4].t_pc == pytest.approx(1_700_000_004, abs=1e-3)
    png = tmp_path / "datos.png"
    assert dibujar_csv(ruta, png) == 5 and png.stat().st_size > 1000


def test_serie_temporal_ventana():
    s = SerieTemporal(ventana_s=10)
    for k in range(30):
        s.anadir(Medida(k, float(k), t_pc=1000 + k))
    x, y = s.ventana()
    assert x[-1] == 0 and min(x) >= -10 and y[-1] == 29
    assert s.estadisticas()["n"] == 11


def test_grafica_viva_sin_pantalla():
    import matplotlib
    matplotlib.use("Agg")
    from esp32pc.grafica import GraficaViva
    s = SerieTemporal()
    for k in range(10):
        s.anadir(Medida(k, 20 + k / 10, t_pc=k))
    g = GraficaViva(s)
    (linea,) = g.actualizar()
    assert len(linea.get_xdata()) == 10


def test_conectar_rechaza_esquemas_desconocidos():
    with pytest.raises(ValueError):
        conectar("gopher://placa")
