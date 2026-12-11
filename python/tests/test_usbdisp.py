"""Pruebas de los programas de PC del capítulo 56 (usbdisp) sin
placa: descriptor MS OS 2.0 contra el main.cpp de 56f, cliente pyusb
con un dispositivo falso, caudal CDC por un pseudoterminal, informes
HID y mensajes MIDI.
"""
from __future__ import annotations

import os
import struct
import sys
import threading
import tty
from pathlib import Path
from types import SimpleNamespace

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from usbdisp import caudal_cdc, hid, midi, msos20, vendor  # noqa: E402

REPO = Path(__file__).resolve().parents[2]
MAIN_56F = REPO / "proyectos/56f-vendor-winusb/src/main.cpp"


# ------------------------------------------------------ MS OS 2.0
def test_msos20_mide_lo_que_anuncia_el_bos_del_nucleo():
    fuente = msos20.de_fuente(MAIN_56F)
    datos = msos20.construir(fuente["guid"])
    assert len(datos) == fuente["largo"] == 0xB2


def test_msos20_estructura():
    guid = "{37415076-49AB-4F0D-B93F-4C4E9D39987A}"
    d = msos20.analizar(msos20.construir(guid))
    assert [x["tipo"] for x in d] == ["cabecera", "configuración",
                                      "función", "ID compatible",
                                      "propiedad del registro"]
    assert d[0]["windows"] == 0x06030000 and d[3]["id"] == "WINUSB"
    assert d[4]["nombre"] == "DeviceInterfaceGUIDs"
    assert d[4]["valores"] == [guid] and d[4]["largo"] == 132


def test_msos20_con_la_misma_forma_que_el_del_nucleo():
    # el del núcleo 3.3.13 (esp32-hal-tinyusb.c) usa otro GUID del
    # mismo largo: los 46 primeros bytes deben ser idénticos
    a = msos20.construir("{975F44D9-0D08-43FD-8B3E-127CA8AFFF9D}")
    b = msos20.construir("{37415076-49AB-4F0D-B93F-4C4E9D39987A}")
    assert a[:46] == b[:46] and len(a) == len(b)


def test_msos20_roto():
    datos = bytearray(msos20.construir("{X}"))
    datos[8] += 1                         # wTotalLength mal
    with pytest.raises(ValueError):
        msos20.analizar(bytes(datos))


# ------------------------------------------------ vendor con pyusb
class DispositivoFalso:
    """Imita a usb.core.Device con el firmware de 56f."""

    def __init__(self):
        self.led, self.recibidos, self.pendiente = False, 0, b""
        eps = [SimpleNamespace(bEndpointAddress=0x01),
               SimpleNamespace(bEndpointAddress=0x81)]

        class Interfaz:                   # se recorre como en pyusb
            bInterfaceClass = 0xFF

            def __iter__(self):
                return iter(eps)
        self.cfg = [Interfaz()]

    def get_active_configuration(self):
        return self.cfg

    def ctrl_transfer(self, tipo, pet, valor, indice, datos, plazo):
        if tipo == vendor.SALIDA and pet == vendor.PET_LED:
            self.led = bool(valor)
            return 0
        if tipo == vendor.ENTRADA and pet == vendor.PET_ESTADO:
            return bytearray(struct.pack("<II", 1234, self.recibidos))
        if tipo == vendor.SALIDA and pet == vendor.PET_REINICIA:
            self.recibidos = 0
            return 0
        raise IOError("[Errno 32] Pipe error")   # STALL

    def write(self, ep, datos, plazo):
        assert ep == 0x01
        self.recibidos += len(datos)
        self.pendiente += bytes(datos)
        return len(datos)

    def read(self, ep, n, plazo):
        assert ep == 0x81
        trozo, self.pendiente = self.pendiente[:n], self.pendiente[n:]
        return bytearray(trozo)


def test_vendor_peticiones_y_eco():
    d = DispositivoFalso()
    v = vendor.Vendor56f(d)
    assert (v.ep_out, v.ep_in) == (0x01, 0x81)
    v.led(True)
    assert d.led
    assert v.eco(b"hola" * 40) == b"hola" * 40
    assert v.estado() == {"t_ms": 1234, "recibidos": 160}
    v.reiniciar()
    assert v.estado()["recibidos"] == 0
    reloj = iter([0.0, 0.5])
    assert v.caudal(64 * 100, lambda: next(reloj)) == pytest.approx(
        12.8)


def test_vendor_peticion_desconocida_es_stall():
    with pytest.raises(IOError):
        DispositivoFalso().ctrl_transfer(0xC0, 0x99, 0, 0, 1, 100)


# --------------------------------------------- caudal CDC por pty
@pytest.mark.skipif(sys.platform == "win32", reason="pty")
def test_caudal_cdc_con_placa_simulada():
    import serial
    maestro, esclavo = os.openpty()
    tty.setraw(esclavo)

    def placa():                          # imita a 56c
        linea = b""
        while True:
            try:
                b = os.read(maestro, 1)
            except OSError:
                return
            if b != b"\n":
                linea += b
                continue
            orden, n = linea.split()
            n = int(n)
            if orden == b"ENVIA":
                os.write(maestro, bytes(k & 0xFF for k in range(n)))
            else:
                k = 0
                while k < n:
                    k += len(os.read(maestro, n - k))
                os.write(maestro, f"OK {n} 2000\n".encode())
            linea = b""

    threading.Thread(target=placa, daemon=True).start()
    with serial.Serial(os.ttyname(esclavo), 115200, timeout=2) as p:
        ida = caudal_cdc.medir_envio(p, 3000)
        vuelta = caudal_cdc.medir_recepcion(p, 1000)
    os.close(maestro)
    os.close(esclavo)
    assert ida["ok"] and ida["bytes"] == 3000
    assert vuelta["kB_s"] == pytest.approx(500.0)   # 1000 B en 2 ms


def test_patron_de_56c():
    assert caudal_cdc.patron_correcto(bytes(range(256)) * 2)
    assert not caudal_cdc.patron_correcto(b"\x00\x02")


# ------------------------------------------------------------ HID
def test_informes_hid():
    t = hid.informe(bytes([1, 0x02, 0, 0x0B, 0, 0, 0, 0, 0]))
    assert t == {"tipo": "teclado", "modificadores": ["Mayús izq."],
                 "teclas": ["h"]}
    r = hid.informe(bytes([2, 1, 0xF6, 5, 0, 0]))
    assert (r["izq"], r["dx"], r["dy"]) == (True, -10, 5)
    m = hid.informe(bytes([3]) + struct.pack("<6bBI", 127, -127, 0, 0,
                                             0, 0, 0, 1 << 11 | 1))
    assert (m["x"], m["y"], m["botones"]) == (127, -127, [0, 11])
    with pytest.raises(ValueError):
        hid.informe(bytes([2, 0]))


# ----------------------------------------------------------- MIDI
def test_midi_paquetes_y_flujo():
    p = midi.a_usb(0x90, 60, 100)
    assert p == bytes([0x09, 0x90, 60, 100])
    assert midi.paquete_usb(p)["nota"] == 60
    # running status: un solo 0x90 para dos notas; 0xF8 en medio
    f = midi.flujo(bytes([0x90, 60, 100, 0xF8, 64, 0, 0xE0, 0, 0x40]))
    assert [m["tipo"] for m in f] == ["nota on", "nota off",
                                      "pitch bend"]
    assert f[2]["valor"] == 0             # 0x2000 = centro
    d = midi.Flujo()
    assert d.anadir(bytes([0xB0, 1])) == []        # partido
    assert d.anadir(bytes([64]))[0]["valor"] == 64
