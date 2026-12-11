"""Pruebas de buscar_esp32.py (capítulo 17) sin placas: se sustituye
serial.tools.list_ports.comports() por una lista de puertos falsos
como los que darían Linux, Windows y macOS.
"""
from __future__ import annotations

import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import buscar_esp32 as b  # noqa: E402


def puerto(device, vid=None, pid=None, serie=None, desc="n/a"):
    return SimpleNamespace(device=device, vid=vid, pid=pid,
                           serial_number=serie, description=desc)


LINUX = [puerto("/dev/ttyUSB0", 0x10C4, 0xEA60, "0001"),
         puerto("/dev/ttyACM0", 0x303A, 0x1001, "84:F7:03:12:34:56"),
         puerto("/dev/ttyS0")]
WINDOWS = [puerto("COM1"), puerto("COM7", 0x1A86, 0x7523),
           puerto("COM12", 0x2341, 0x0043, desc="Arduino Uno")]
MACOS = [puerto("/dev/cu.usbserial-1420", 0x1A86, 0x55D4),
         puerto("/dev/cu.usbmodem1101", 0x303A, 0x0002),
         puerto("/dev/cu.Bluetooth-Incoming-Port")]


@pytest.fixture
def sistema(monkeypatch):
    def poner(lista):
        monkeypatch.setattr(b.list_ports, "comports", lambda: lista)
    return poner


def test_linux(sistema):
    sistema(LINUX)
    r = b.buscar()
    assert [p["puerto"] for p in r] == ["/dev/ttyACM0", "/dev/ttyUSB0"]
    assert r[0]["nativo"] and r[0]["controlador"] == "cdc_acm"
    assert r[1]["chip"].startswith("CP210x")


def test_windows_ignora_otras_placas(sistema):
    sistema(WINDOWS)
    r = b.buscar()
    assert [(p["puerto"], p["chip"][:5]) for p in r] == \
        [("COM7", "CH340")]
    assert len(b.buscar(todos=True)) == 3


def test_macos(sistema):
    sistema(MACOS)
    chips = {p["puerto"]: p["chip"] for p in b.buscar()}
    assert chips["/dev/cu.usbserial-1420"].startswith("CH9102")
    assert "TinyUSB" in chips["/dev/cu.usbmodem1101"]


def test_pid_espressif_desconocido(sistema):
    sistema([puerto("/dev/ttyACM3", 0x303A, 0x4001)])
    assert "sin catalogar" in b.buscar()[0]["chip"]


def test_cada_entrada_tiene_fuente():
    assert all(fuente for _, _, fuente in b.CHIPS.values())


def test_main_sin_placas(sistema, capsys):
    sistema([puerto("COM1")])
    assert b.main([]) == 1
    assert "ninguna placa" in capsys.readouterr().err


def test_main_uno(sistema, capsys):
    sistema(LINUX)
    assert b.main(["--uno"]) == 0
    assert capsys.readouterr().out.strip() == "/dev/ttyACM0"
