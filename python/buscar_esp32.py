"""Encuentra las placas ESP32 conectadas por USB y dice qué chip USB
llevan. Funciona igual en Linux, Windows y macOS, porque pregunta a
pyserial (serial.tools.list_ports), que lee el VID y el PID de cada
puerto serie en los tres sistemas.

    python buscar_esp32.py            # tabla de puertos reconocidos
    python buscar_esp32.py --todos    # también los desconocidos
    python buscar_esp32.py --uno      # solo el nombre del primero

Fuentes de cada VID:PID: tabla CHIPS (columna «fuente»).
Requiere pyserial 3.5 (pip install pyserial==3.5).
"""
from __future__ import annotations

import argparse
import sys

from serial.tools import list_ports

# (VID, PID): (chip, controlador habitual en Linux, fuente)
CHIPS = {
    (0x10C4, 0xEA60): ("CP210x (Silicon Labs)", "cp210x",
                       "Linux drivers/usb/serial/cp210x.c"),
    (0x1A86, 0x7523): ("CH340 (WCH)", "ch341",
                       "Linux drivers/usb/serial/ch341.c"),
    (0x1A86, 0x7522): ("CH340 (WCH)", "ch341",
                       "Linux drivers/usb/serial/ch341.c"),
    (0x1A86, 0x55D4): ("CH9102 (WCH)", "cdc_acm",
                       "WCH CH343SER.INF; 99-platformio-udev.rules"),
    (0x0403, 0x6001): ("FT232R (FTDI)", "ftdi_sio",
                       "Linux drivers/usb/serial/ftdi_sio_ids.h"),
    (0x0403, 0x6010): ("FT2232 (FTDI, ESP-Prog)", "ftdi_sio",
                       "Linux drivers/usb/serial/ftdi_sio_ids.h"),
    (0x0403, 0x6014): ("FT232H (FTDI)", "ftdi_sio",
                       "Linux drivers/usb/serial/ftdi_sio_ids.h"),
    (0x0403, 0x6015): ("FT-X (FTDI)", "ftdi_sio",
                       "Linux drivers/usb/serial/ftdi_sio_ids.h"),
    (0x303A, 0x1001): ("USB-Serial/JTAG integrado (Espressif)",
                       "cdc_acm", "pioarduino boards/*.json, hwids"),
    (0x303A, 0x0002): ("USB OTG con TinyUSB (Espressif, S2/S3)",
                       "cdc_acm", "arduino-esp32 USB.cpp, USB_PID"),
}
VID_ESPRESSIF = 0x303A


def clasificar(puerto) -> dict | None:
    """Datos de un puerto si su VID:PID es de una placa ESP32."""
    if puerto.vid is None:
        return None                   # puerto sin USB (p. ej. COM1)
    clave = (puerto.vid, puerto.pid)
    if clave in CHIPS:
        chip, controlador, fuente = CHIPS[clave]
    elif puerto.vid == VID_ESPRESSIF:
        chip, controlador, fuente = ("Espressif, PID sin catalogar",
                                     "cdc_acm", "VID 303A")
    else:
        return None
    return {"puerto": puerto.device, "vid": puerto.vid,
            "pid": puerto.pid, "chip": chip,
            "controlador": controlador, "fuente": fuente,
            "serie": puerto.serial_number or "",
            "nativo": puerto.vid == VID_ESPRESSIF}


def buscar(todos: bool = False) -> list[dict]:
    """Recorre los puertos serie del sistema, ordenados por nombre."""
    encontrados = []
    for p in sorted(list_ports.comports(), key=lambda p: p.device):
        datos = clasificar(p)
        if datos:
            encontrados.append(datos)
        elif todos:
            encontrados.append({
                "puerto": p.device, "vid": p.vid, "pid": p.pid,
                "chip": p.description or "desconocido",
                "controlador": "", "fuente": "", "serie": "",
                "nativo": False})
    return encontrados


def formato_id(vid, pid) -> str:
    return "—" if vid is None else f"{vid:04X}:{pid:04X}"


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--todos", action="store_true",
                    help="muestra también los puertos no ESP32")
    ap.add_argument("--uno", action="store_true",
                    help="imprime solo el primer puerto (para scripts)")
    a = ap.parse_args(argv)
    placas = buscar(a.todos)
    if not placas:
        print("No hay ninguna placa ESP32 a la vista. ¿Cable de solo "
              "carga? ¿Falta el controlador?", file=sys.stderr)
        return 1
    if a.uno:
        print(placas[0]["puerto"])
        return 0
    for p in placas:
        tipo = "USB nativo" if p["nativo"] else "conversor"
        print(f"{p['puerto']:<24} {formato_id(p['vid'], p['pid'])}  "
              f"{tipo:<10} {p['chip']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
