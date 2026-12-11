"""Pruebas del cliente bleak (capítulos 45 y 46) SIN radio.

BleakScanner y BleakClient se sustituyen por clases falsas que
imitan la API de bleak 3.1.0 que usa el cliente: discover(...,
return_adv=True), find_device_by_filter, el contexto async with,
read_gatt_char, start_notify, write_gatt_char y stop_notify. El
periférico falso se comporta como el firmware 45b y 46j.
"""
from __future__ import annotations

import asyncio
import sys
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from ble import balizas, cliente, gatt, termometros  # noqa: E402

h = bytes.fromhex


def anuncio(nombre=None, rssi=-60, servicios=(), sd=None, md=None):
    return SimpleNamespace(local_name=nombre, rssi=rssi,
                           service_uuids=list(servicios),
                           service_data=sd or {},
                           manufacturer_data=md or {})


XIAOMI = (SimpleNamespace(address="A4:C1:38:EE:C8:5C"),
          anuncio("ATC_EEC85C", -70,
                  sd={cliente.UUID_181A:
                      h("5cc8ee38c1a4b008c314ca0a501405")}))
BALIZA = (SimpleNamespace(address="24:6F:28:00:00:46"),
          anuncio(None, -50, md={0x004C: balizas.construir_ibeacon(
              bytes(16), 1, 46, -59)[2:]}))
ESP_45B = (SimpleNamespace(address="24:6F:28:00:00:45"),
           anuncio("Fabrica-45b", -40,
                   servicios=[gatt.SERVICIO_FABRICA]))


class EscanerFalso:
    vistos = {"x": XIAOMI, "b": BALIZA, "e": ESP_45B}

    @classmethod
    async def discover(cls, timeout, return_adv):
        assert return_adv is True
        return cls.vistos

    @classmethod
    async def find_device_by_filter(cls, filtro, timeout):
        for d, a in cls.vistos.values():
            if filtro(d, a):
                return d
        return None


class ClienteFalso:
    """Imita a 45b (temperatura y LED) y a 46j (caudal)."""
    escrituras: list = []

    def __init__(self, dispositivo):
        self.dispositivo = dispositivo
        self.suscritas = {}

    async def __aenter__(self):
        return self

    async def __aexit__(self, *exc):
        return False

    async def read_gatt_char(self, uuid):
        assert uuid == gatt.CAR_TEMP
        return bytearray((2345).to_bytes(2, "little", signed=True))

    async def start_notify(self, uuid, cb):
        self.suscritas[uuid] = cb
        if uuid == gatt.CAR_TEMP:   # dos notificaciones, una sin dato
            cb(None, bytearray(h("6409")))         # 0x0964 = 24,04 °C
            cb(None, bytearray(h("0080")))
        else:                          # 46j: bloques 0, 1 y 3 (falta 2)
            for t, n in enumerate((0, 1, 3)):
                bloque = n.to_bytes(4, "little") + bytes(240)
                cb(None, bytearray(bloque))

    async def write_gatt_char(self, uuid, datos, response):
        ClienteFalso.escrituras.append((uuid, bytes(datos), response))

    async def stop_notify(self, uuid):
        self.suscritas.pop(uuid)


def test_escanear_ordena_e_interpreta():
    filas = asyncio.run(cliente.escanear(0.1, EscanerFalso))
    assert [f[2] for f in filas] == [-40, -50, -70]
    lecturas = {f[0]: f[3] for f in filas}
    m = lecturas["A4:C1:38:EE:C8:5C"][0]
    assert isinstance(m, termometros.Medida) and m.temperatura == 22.24
    assert lecturas["24:6F:28:00:00:46"][0].minor == 46
    assert lecturas["24:6F:28:00:00:45"] == []


def test_sensor_45b_lee_notifica_y_escribe_led():
    ClienteFalso.escrituras.clear()
    t = asyncio.run(cliente.sensor_45b(0.01, led=1,
                                       escaner=EscanerFalso,
                                       cliente=ClienteFalso))
    assert t == [23.45, 24.04, None]
    assert ClienteFalso.escrituras == [(gatt.CAR_LED, b"\x01", True)]


def test_sensor_sin_periferico():
    class Vacio(EscanerFalso):
        vistos = {"x": XIAOMI}
    try:
        asyncio.run(cliente.sensor_45b(0.01, escaner=Vacio,
                                       cliente=ClienteFalso))
    except RuntimeError as e:
        assert "45b" in str(e)
    else:
        raise AssertionError("debía fallar")


def test_caudal_cuenta_perdidas():
    reloj = iter([0.0, 0.5, 1.0]).__next__
    c = asyncio.run(cliente.caudal_46j(0.01, EscanerFalso, ClienteFalso,
                                       reloj=reloj))
    assert (c.bloques, c.perdidos, c.bytes) == (3, 1, 3 * 244)
    assert c.kbit_s() == 3 * 244 * 8 / 1.0 / 1000


def test_interpretar_ignora_lo_desconocido():
    assert cliente.interpretar({cliente.UUID_181A: bytes(5)},
                               {0x004C: b"\x10\x05"}) == []
