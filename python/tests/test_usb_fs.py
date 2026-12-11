"""Pruebas del decodificador USB full speed (capítulo 17).

CRC contra los valores de comprobación del catálogo reveng, ida y
vuelta de una transacción SETUP completa, NRZI con relleno y fallos.
"""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from decodificadores import errores  # noqa: E402
from decodificadores.usb_fs import (  # noqa: E402
    DecodificadorUSBFS, bits_lsb, crc5, crc16, datos, handshake, nrzi,
    rellenar, senal_usb_fs, sof, token)

FS = 48e6           # 4 muestras por bit a 12 Mbit/s
# GET_DESCRIPTOR(dispositivo, 64 bytes): el primer SETUP de la
# enumeración
SETUP = bytes([0x80, 0x06, 0x00, 0x01, 0x00, 0x00, 0x40, 0x00])


def test_crc_valores_de_comprobacion():
    assert crc5(bits_lsb(b"123456789")) == 0x19
    assert crc16(b"123456789") == 0xB4C8


def test_token_setup_direccion_0():
    assert token("SETUP", 0, 0) == bytes([0x2D, 0x00, 0x10])


def test_relleno_y_nrzi():
    assert rellenar([1] * 8) == [1] * 6 + [0, 1, 1]
    assert nrzi([0, 0, 0, 0, 0, 0, 0, 1]) == list("KJKJKJKK")


def transaccion():
    return [sof(42), token("SETUP", 0, 0), datos("DATA0", SETUP),
            handshake("ACK"), token("IN", 0, 0), datos("DATA1", b""),
            handshake("NAK"), datos("DATA1", b"\xff" * 16)]


def test_ida_y_vuelta():
    pk = transaccion()
    ev = DecodificadorUSBFS().decodificar(senal_usb_fs(pk, FS))
    assert not errores(ev)
    assert [e.extra["bytes"] for e in ev] == pk
    assert ev[0].extra["trama"] == 42
    assert ev[2].extra["datos"] == SETUP


@pytest.mark.parametrize("error", [-0.0025, 0.0025])
def test_tolerancia_de_reloj(error):
    # ±0,25 %: la tolerancia de full speed en la especificación
    ev = DecodificadorUSBFS().decodificar(
        senal_usb_fs(transaccion(), FS, error_reloj=error))
    assert not errores(ev)


def test_sin_relleno_se_detecta():
    pk = transaccion()
    ev = DecodificadorUSBFS().decodificar(
        senal_usb_fs(pk, FS, sin_relleno=(7,)))
    assert "siete unos" in errores(ev)[0].error


def test_crc16_mala():
    malo = bytearray(datos("DATA0", SETUP))
    malo[3] ^= 0x01
    tr = senal_usb_fs([bytes(malo)], FS)
    ev = DecodificadorUSBFS().decodificar(tr)
    assert errores(ev)[0].error == "CRC16 mala"


def test_crc5_mala():
    malo = bytearray(token("IN", 5, 1))
    malo[1] ^= 0x02                     # otra dirección, misma CRC
    tr = senal_usb_fs([bytes(malo)], FS)
    ev = DecodificadorUSBFS().decodificar(tr)
    assert errores(ev)[0].error == "CRC5 mala"


def test_pid_con_complemento_malo():
    ev = DecodificadorUSBFS().decodificar(senal_usb_fs([b"\x2C"], FS))
    assert "PID" in errores(ev)[0].error
