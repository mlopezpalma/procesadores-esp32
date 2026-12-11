"""Maestro Modbus del libro con pymodbus (capítulos 54 y 55).

Lee el medidor SDM120 o PZEM-004T y el ESP32 esclavo del 54b, por
Modbus TCP o por RTU con un adaptador USB-RS-485, y escribe en el ESP32.

    python -m modbus.cliente --tcp 127.0.0.1:5020 sdm120 1
    python -m modbus.cliente --serie /dev/ttyUSB0 --paridad N pzem 2
    python -m modbus.cliente --serie COM5 esp32 10 --rele1 1
En Windows el puerto es COM5; en macOS, /dev/cu.usbserial-…
"""
from __future__ import annotations

import argparse

from pymodbus.client import ModbusSerialClient, ModbusTcpClient

from .mapas import ESP32_ESCLAVO, PZEM004T, SDM120, de_registros

MAPAS = {"sdm120": SDM120, "pzem": PZEM004T, "esp32": ESP32_ESCLAVO}


class ErrorModbus(RuntimeError):
    """Respuesta de excepción o falta de respuesta."""


def _comprobar(rr):
    if rr.isError():
        raise ErrorModbus(str(rr))
    return rr


def leer(cliente, mapa, esclavo: int) -> dict[str, float]:
    """Lee todos los registros de lectura (04) y retención (03) del
    mapa, uno por petición, y los devuelve con su escala aplicada."""
    res = {}
    for r in mapa:
        if r.tabla == "lectura":
            rr = cliente.read_input_registers(r.direccion, count=r.n,
                                              device_id=esclavo)
        elif r.tabla == "retencion":
            rr = cliente.read_holding_registers(r.direccion, count=r.n,
                                                device_id=esclavo)
        elif r.tabla == "bobina":
            rr = cliente.read_coils(r.direccion, count=1,
                                    device_id=esclavo)
        else:
            rr = cliente.read_discrete_inputs(r.direccion, count=1,
                                              device_id=esclavo)
        _comprobar(rr)
        if r.tabla in ("bobina", "entrada"):
            res[r.nombre] = int(rr.bits[0])
        else:
            res[r.nombre] = de_registros(r, rr.registers)
    return res


def poner_rele(cliente, esclavo: int, rele: int, encendido: bool):
    """Función 05 sobre las bobinas 0 y 1 del ESP32 del 54b."""
    return _comprobar(cliente.write_coil(rele, encendido,
                                         device_id=esclavo))


def poner_periodo(cliente, esclavo: int, ms: int):
    """Función 06 sobre el registro de retención 0 del 54b."""
    return _comprobar(cliente.write_register(0, ms, device_id=esclavo))


def abrir(a):
    if a.serie:
        # 8E1 es lo que pide la norma por defecto; el SDM120 sale de
        # fábrica a 2400 8N1 y el PZEM-004T trabaja a 9600 8N1
        c = ModbusSerialClient(a.serie, baudrate=a.baudios, bytesize=8,
                               parity=a.paridad, stopbits=1,
                               timeout=0.5)
    else:
        host, _, puerto = a.tcp.partition(":")
        c = ModbusTcpClient(host, port=int(puerto or 502), timeout=1)
    if not c.connect():
        raise SystemExit("no se pudo abrir la conexión")
    return c


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description="Maestro Modbus del libro")
    g = p.add_mutually_exclusive_group(required=True)
    g.add_argument("--tcp",
                   help="anfitrión[:puerto], p. ej. 127.0.0.1:5020")
    g.add_argument("--serie", help="/dev/ttyUSB0, COM5…")
    p.add_argument("--baudios", type=int, default=9600)
    p.add_argument("--paridad", choices=("N", "E", "O"), default="E")
    p.add_argument("equipo", choices=sorted(MAPAS))
    p.add_argument("esclavo", type=int)
    p.add_argument("--rele1", type=int, choices=(0, 1))
    p.add_argument("--periodo", type=int, help="ms (solo esp32)")
    a = p.parse_args(argv)
    c = abrir(a)
    try:
        if a.rele1 is not None:
            poner_rele(c, a.esclavo, 0, bool(a.rele1))
        if a.periodo is not None:
            poner_periodo(c, a.esclavo, a.periodo)
        for nombre, v in leer(c, MAPAS[a.equipo], a.esclavo).items():
            print(f"{nombre:20s} {v:12.3f}")
    except ErrorModbus as e:
        print("ERROR:", e)
        return 1
    finally:
        c.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
