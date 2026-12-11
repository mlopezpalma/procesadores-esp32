"""Pruebas de matter.onboarding (capítulo 50) con ejemplos conocidos.

Fuentes de los valores esperados:
- connectedhomeip, src/setup_payload/tests/TestQRCode.cpp: base38 de
  "Hello World!", de 0xFF, 0xFFFF y 0xFFFFFF, y el QR de la carga
  por defecto de TestHelpers.h (VID 12, PID 1, SoftAP,
  discriminador 128, código 2048) = MT:M5L90MP500K64J00000.
- connectedhomeip, src/setup_payload/tests/TestManualCode.cpp:
  código 12345679 y discriminador 2560 -> 2412950753 + Verhoeff;
  flujo propio -> 6412950753 0000000000 y 6412950753 45367 14526.
- Biblioteca Matter de arduino-esp32 3.3.13: README.md (código 20202021,
  discriminador 0xF00 -> manual 34970112332) y
  examples/Lighting/MatterOnOffLight/README.md (QR con PID 0x8005,
  MT:6FCJ142C00KA0648G00).
- connectedhomeip, docs/development_controllers/chip-tool/
  chip_tool_guide.md: QR MT:Y.K9042C00KA0648G00 y código manual
  largo 749701123365521327694 (VID 0xFFF1, PID 0x8001).
"""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from matter.__main__ import main as cli  # noqa: E402
from matter.onboarding import (BLE, SOFTAP, Carga, base38,  # noqa: E402
                               codigo_manual, de_base38, empaquetar,
                               leer_codigo_manual, leer_qr, qr,
                               verhoeff, verhoeff_valido)


@pytest.mark.parametrize("datos,texto", [
    (b"Hello World!", "KKHF3W2S013OPM3EJX11"),
    (b"\xff", "R6"), (b"\xff\xff", "NE71"), (b"\xff\xff\xff", "PLS18"),
    (bytes([35]), "Z0"), (bytes([255, 0]), "R600"),
])
def test_base38(datos, texto):
    assert base38(datos) == texto
    assert de_base38(texto) == datos


def test_base38_errores():
    assert de_base38("A0") == bytes([10])
    for malo in ("S6", "OE71", "QLS18", "a0", "0[", "123"):
        with pytest.raises(ValueError):
            de_base38(malo)


def test_qr_referencia_csa():
    c = Carga(128, 2048, vid=12, pid=1, descubrimiento=SOFTAP)
    assert len(empaquetar(c)) == 11            # 88 bits
    assert qr(c) == "MT:M5L90MP500K64J00000"
    assert leer_qr("MT:M5L90MP500K64J00000") == c


def test_qr_de_la_biblioteca_arduino():
    c = Carga(0xF00, 20202021, vid=0xFFF1, pid=0x8005,
              descubrimiento=BLE)
    assert qr(c) == "MT:6FCJ142C00KA0648G00"
    assert len(qr(c)) == 3 + 19


def test_codigo_manual_corto():
    assert codigo_manual(Carga(0xF00, 20202021)) == "34970112332"
    esperado = "2412950753"
    assert codigo_manual(Carga(2560, 12345679)) == \
        esperado + verhoeff(esperado)


def test_codigo_manual_largo():
    for vid, pid, cuerpo in ((0, 0, "64129507530000000000"),
                             (45367, 14526, "64129507534536714526")):
        c = Carga(2560, 12345679, vid=vid, pid=pid, flujo=2)
        assert codigo_manual(c) == cuerpo + verhoeff(cuerpo)
        assert len(codigo_manual(c)) == 21


def test_leer_codigo_manual():
    r = leer_codigo_manual("3497-011-2332")
    assert r == {"largo": False, "discriminador_corto": 0xF,
                 "codigo": 20202021}


def test_verhoeff_detecta_errores():
    bueno = "34970112332"
    assert verhoeff_valido(bueno)
    # cualquier cifra cambiada se detecta
    for i in range(len(bueno)):
        for d in "0123456789":
            if d != bueno[i]:
                malo = bueno[:i] + d + bueno[i + 1:]
                assert not verhoeff_valido(malo)
    # y cualquier trasposición de dos cifras vecinas distintas
    for i in range(len(bueno) - 1):
        if bueno[i] != bueno[i + 1]:
            t = bueno[:i] + bueno[i + 1] + bueno[i] + bueno[i + 2:]
            assert not verhoeff_valido(t)
    with pytest.raises(ValueError):
        leer_codigo_manual("34970112333")


@pytest.mark.parametrize("codigo", [0, 11111111, 12345678, 87654321,
                                    99999999, 1 << 27])
def test_codigos_prohibidos(codigo):
    with pytest.raises(ValueError):
        qr(Carga(3840, codigo))


def test_cli(capsys):
    assert cli(["codigos"]) == 0
    salida = capsys.readouterr().out
    assert "MT:Y.K9042C00KA0648G00" in salida
    assert "34970112332" in salida
    assert cli(["leer", "34970112332"]) == 0


def test_ejemplos_de_la_guia_de_chip_tool():
    c = Carga(3840, 20202021, vid=0xFFF1, pid=0x8000)
    assert qr(c) == "MT:Y.K9042C00KA0648G00"
    largo = Carga(3840, 20202021, vid=0xFFF1, pid=0x8001)
    assert codigo_manual(largo, largo=True) == "749701123365521327694"
    r = leer_codigo_manual("749701123365521327694")
    assert (r["vid"], r["pid"]) == (0xFFF1, 0x8001)
