"""Esclavos Modbus simulados con pymodbus (capítulos 54 y 55).

Un solo proceso hace de «bus» con tres dispositivos:
  dirección 1   medidor Eastron SDM120 (flotantes, función 04)
  dirección 2   medidor PZEM-004T v3.0 (enteros con escala)
  dirección 10  el ESP32 esclavo del proyecto 54b (mapa del libro)

Se sirve de tres maneras:
  --tcp 5020          Modbus TCP (cabecera MBAP), como un equipo de red
  --rtu-tcp 5021      tramas RTU (con CRC) dentro de TCP: un bus RS-485
                      «de mentira» para probar la pasarela sin cables
  --serie /dev/ttyUSB0 --baudios 9600   RTU por un adaptador USB-RS-485

    python -m modbus.esclavo_simulado --tcp 5020
"""
from __future__ import annotations

import argparse
import asyncio

from pymodbus import FramerType
from pymodbus.server import (ModbusSerialServer, ModbusTcpServer)
from pymodbus.simulator import DataType, SimData, SimDevice

from .mapas import (ESP32_ESCLAVO, PERIODO_MAX_MS, PERIODO_MIN_MS,
                    PZEM004T, SDM120, a_registros)

# Valores de partida (los comprueban las pruebas)
VALORES_SDM120 = {"tension": 230.5, "corriente": 1.25,
                  "potencia": 276.0,
                  "frecuencia": 50.0, "energia_importada": 1234.5}
VALORES_PZEM = {"tension": 229.8, "corriente": 0.437, "potencia": 98.6,
                "energia": 15230, "frecuencia": 50.0,
                "factor_potencia": 0.98, "alarma": 0}
VALORES_ESP32 = {"segundos_encendido": 3600, "tension_adc": 1650,
                 "peticiones": 0, "temperatura": 23.4,
                 "periodo_ms": 1000, "umbral_mv": 2000}


def _registros(mapa, valores, tabla, tamano):
    """Lista de registros de una tabla, rellena con ceros."""
    regs = [0] * tamano
    for r in mapa:
        if r.tabla == tabla and r.nombre in valores:
            for k, v in enumerate(a_registros(r, valores[r.nombre])):
                regs[r.direccion + k] = v
    return regs


def _bloque(regs, solo_lectura=False):
    return [SimData(0, values=regs, datatype=DataType.REGISTERS,
                    readonly=solo_lectura)]


async def _accion_esp32(function_code, start_address, address, count,
                        current_registers, set_values):
    """Lo que hace el firmware del 54b al recibir una escritura: rechaza
    un periodo fuera de límites con la excepción 03 (ILLEGAL DATA
    VALUE)."""
    if function_code in (6, 16) and set_values and address == 0:
        if not PERIODO_MIN_MS <= set_values[0] <= PERIODO_MAX_MS:
            from pymodbus.constants import ExcCodes
            return ExcCodes.ILLEGAL_VALUE
    return None


def dispositivos() -> list[SimDevice]:
    """Los tres esclavos simulados. Cada uno con sus cuatro tablas
    separadas (bobinas, entradas, retención, lectura), como en la
    especificación."""
    sdm = SimDevice(id=1, simdata=(
        [SimData(0, values=[False] * 8, datatype=DataType.BITS)],
        [SimData(0, values=[False] * 8, datatype=DataType.BITS)],
        _bloque([0] * 8),
        _bloque(_registros(SDM120, VALORES_SDM120, "lectura", 0x4A),
                True),
    ))
    pzem = SimDevice(id=2, simdata=(
        [SimData(0, values=[False] * 8, datatype=DataType.BITS)],
        [SimData(0, values=[False] * 8, datatype=DataType.BITS)],
        _bloque([0] * 8),
        _bloque(_registros(PZEM004T, VALORES_PZEM, "lectura", 10),
                True),
    ))
    esp = SimDevice(id=10, action=_accion_esp32, simdata=(
        [SimData(0, values=[False, False], datatype=DataType.BITS)],
        [SimData(0, values=[True], datatype=DataType.BITS)],
        _bloque(_registros(ESP32_ESCLAVO, VALORES_ESP32, "retencion",
                           2)),
        _bloque(_registros(ESP32_ESCLAVO, VALORES_ESP32, "lectura", 5),
                True),
    ))
    return [sdm, pzem, esp]


IDS = (1, 2, 10)


def _silencio(rtu: bool):
    """En un bus real, un esclavo que no existe no contesta. pymodbus
    3.16 responde con una excepción; este filtro la descarta antes de
    enviarla (la unidad está en el byte 0 en RTU y en el 6 en TCP)."""
    k = 0 if rtu else 6

    def filtro(enviando: bool, datos: bytes) -> bytes:
        if enviando and len(datos) > k and datos[k] not in IDS:
            return b""
        return datos
    return filtro


def servidor_tcp(puerto: int, rtu: bool = False,
                 anfitrion: str = "127.0.0.1") -> ModbusTcpServer:
    """Servidor TCP; con rtu=True usa tramas RTU dentro de TCP."""
    return ModbusTcpServer(
        dispositivos(), address=(anfitrion, puerto),
        framer=FramerType.RTU if rtu else FramerType.SOCKET,
        ignore_missing_devices=True, trace_packet=_silencio(rtu))


def servidor_serie(puerto: str, baudios: int,
                   paridad: str = "E") -> ModbusSerialServer:
    """Servidor RTU por un adaptador USB-RS-485 (8E1 por defecto, como
    la norma)."""
    return ModbusSerialServer(dispositivos(), framer=FramerType.RTU,
                              port=puerto, baudrate=baudios,
                              bytesize=8, parity=paridad, stopbits=1,
                              ignore_missing_devices=True,
                              trace_packet=_silencio(True))


async def principal(a) -> None:
    if a.serie:
        srv = servidor_serie(a.serie, a.baudios, a.paridad)
    else:
        srv = servidor_tcp(a.rtu_tcp or a.tcp, rtu=bool(a.rtu_tcp),
                           anfitrion=a.anfitrion)
    print("Esclavos simulados 1 (SDM120), 2 (PZEM-004T) y 10 (ESP32)")
    await srv.serve_forever()


def main(argv=None) -> None:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--tcp", type=int, default=5020)
    p.add_argument("--rtu-tcp", type=int)
    p.add_argument("--serie")
    p.add_argument("--baudios", type=int, default=9600)
    p.add_argument("--paridad", choices=("N", "E", "O"), default="E")
    p.add_argument("--anfitrion", default="127.0.0.1",
                   help="0.0.0.0 para aceptar conexiones de la red")
    asyncio.run(principal(p.parse_args(argv)))


if __name__ == "__main__":
    main()
