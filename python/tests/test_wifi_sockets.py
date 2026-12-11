"""Pruebas de python/wifi/sockets_esp32.py (capítulo 40) contra un
ESP32 simulado en 127.0.0.1: órdenes TCP, anuncios UDP y multicast.
"""
from __future__ import annotations

import socket
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "wifi"))

import sockets_esp32 as cli  # noqa: E402
from esp32_simulado import Esp32Simulado  # noqa: E402


def puerto_libre(tipo=socket.SOCK_DGRAM) -> int:
    with socket.socket(socket.AF_INET, tipo) as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


@pytest.fixture
def placa():
    sim = Esp32Simulado().arrancar()
    yield sim
    sim.parar()


def test_interpretar_anuncio():
    assert cli.interpretar_anuncio("ESP32 placa-1A2B 192.168.1.50 3333") \
        == {"nombre": "placa-1A2B", "ip": "192.168.1.50", "puerto": 3333}
    assert cli.interpretar_anuncio("ESP32 placa 999.1.1.1 3333") is None
    assert cli.interpretar_anuncio("hola") is None
    assert cli.interpretar_anuncio("ESP32 placa 10.0.0.1 x") is None


def test_ordenes_tcp(placa):
    ip, p = "127.0.0.1", placa.puerto_tcp
    assert cli.orden(ip, "HOLA", p) == "HOLA placa-SIM0"
    assert cli.orden(ip, "led 1", p) == "OK LED 1"
    assert placa.led is True
    assert cli.orden(ip, "ESTADO", p).endswith("led=1")
    assert cli.orden(ip, "LED 0", p) == "OK LED 0"
    assert cli.orden(ip, "VUELA", p) == "ERROR orden"


def test_descubrir_por_anuncio():
    puerto = puerto_libre()
    sim = Esp32Simulado(destino_anuncio=("127.0.0.1", puerto)).arrancar()
    try:
        vistas = cli.descubrir(1.0, puerto, "127.0.0.1")
    finally:
        sim.parar()
    assert vistas == [{"nombre": "placa-SIM0", "ip": "127.0.0.1",
                       "puerto": sim.puerto_tcp}]


def test_multicast():
    grupo = ("239.10.0.1", puerto_libre())
    try:
        sim = Esp32Simulado(grupo=grupo).arrancar()
    except OSError as e:          # sin multicast en la interfaz lo
        pytest.skip(f"multicast no disponible: {e}")
    try:
        import time
        time.sleep(0.3)           # que el simulado se una al grupo
        r = cli.quien_hay(1.0, grupo[0], grupo[1], "127.0.0.1")
    finally:
        sim.parar()
    if not r:
        pytest.skip("la interfaz lo no entrega multicast")
    assert r[0] == "AQUI placa-SIM0 127.0.0.1"
