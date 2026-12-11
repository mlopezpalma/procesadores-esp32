"""Cliente BLE para el PC con bleak 3.1.0 (capítulos 45 y 46).

Funciona igual en Linux (BlueZ por D-Bus), Windows (WinRT) y macOS
(CoreBluetooth). La radio queda detrás de dos clases, BleakScanner y
BleakClient, que se pueden sustituir por otras falsas: así las pruebas
de tests/test_ble_cliente.py se ejecutan sin Bluetooth.

Toda la interpretación de bytes está en funciones puras (ad,
gatt, balizas, termometros), probadas por separado.
"""
from __future__ import annotations

import asyncio
import time

from . import balizas, gatt, termometros
from .ad import uuid16_a_128

UUID_181A = uuid16_a_128(termometros.SERVICIO)
UUID_FEAA = uuid16_a_128(balizas.EDDYSTONE)


def interpretar(service_data: dict, manufacturer_data: dict) -> list:
    """Lo que el libro sabe leer de un anuncio ya separado por bleak.

    bleak entrega los datos de servicio con el UUID de 128 bits como
    clave y los de fabricante con el Company ID como entero.
    """
    salida = []
    if UUID_181A in service_data:
        try:
            salida.append(termometros.decodificar(
                bytes(service_data[UUID_181A])))
        except termometros.ErrorTermometro:
            pass
    if UUID_FEAA in service_data:
        try:
            salida.append(balizas.eddystone(
                bytes(service_data[UUID_FEAA])))
        except balizas.ErrorBaliza:
            pass
    if balizas.APPLE in manufacturer_data:
        try:
            salida.append(balizas.ibeacon(
                bytes(manufacturer_data[balizas.APPLE])))
        except balizas.ErrorBaliza:
            pass
    return salida


async def escanear(segundos: float = 5.0, escaner=None) -> list:
    """Escucha anuncios y devuelve (dirección, nombre, RSSI, lecturas).

    En macOS la «dirección» es un UUID que asigna CoreBluetooth, no la
    MAC: no la guardes para otro ordenador.
    """
    if escaner is None:
        from bleak import BleakScanner as escaner
    vistos = await escaner.discover(timeout=segundos, return_adv=True)
    filas = []
    for dispositivo, anuncio in vistos.values():
        filas.append((dispositivo.address, anuncio.local_name,
                      anuncio.rssi,
                      interpretar(anuncio.service_data,
                                  anuncio.manufacturer_data)))
    return sorted(filas, key=lambda f: -f[2])


async def buscar_45b(segundos: float, escaner):
    """Primer dispositivo que anuncia el servicio propio del libro."""
    return await escaner.find_device_by_filter(
        lambda d, ad: gatt.SERVICIO_FABRICA in ad.service_uuids,
        timeout=segundos)


async def sensor_45b(segundos: float = 10.0, led: int | None = None,
                     escaner=None, cliente=None) -> list:
    """Se conecta a 45b, lee la temperatura, se suscribe a ella y,
    si se pide, escribe el LED. Devuelve las temperaturas recibidas.
    """
    if escaner is None or cliente is None:
        from bleak import BleakClient, BleakScanner
        escaner = escaner or BleakScanner
        cliente = cliente or BleakClient
    dispositivo = await buscar_45b(10.0, escaner)
    if dispositivo is None:
        raise RuntimeError("no se ve el servicio de 45b: ¿anuncia?")
    lecturas = []

    def al_notificar(_car, datos: bytearray) -> None:
        lecturas.append(gatt.temperatura(bytes(datos)))

    async with cliente(dispositivo) as c:
        lecturas.append(gatt.temperatura(
            bytes(await c.read_gatt_char(gatt.CAR_TEMP))))
        await c.start_notify(gatt.CAR_TEMP, al_notificar)
        if led is not None:
            await c.write_gatt_char(gatt.CAR_LED, bytes([led]),
                                    response=True)
        await asyncio.sleep(segundos)
        await c.stop_notify(gatt.CAR_TEMP)
    return lecturas


class ContadorCaudal:
    """Cuenta bytes y bloques perdidos de las notificaciones de 46j.

    Cada notificación empieza por un número de bloque uint32
    little-endian que el ESP32 incrementa: un salto es una pérdida.
    """

    def __init__(self) -> None:
        self.bytes = 0
        self.bloques = 0
        self.perdidos = 0
        self.ultimo: int | None = None
        self.t0: float | None = None
        self.t1: float | None = None

    def anotar(self, datos: bytes, t: float) -> None:
        n = int.from_bytes(datos[:4], "little")
        if self.ultimo is not None and n > self.ultimo + 1:
            self.perdidos += n - self.ultimo - 1
        self.ultimo = n
        self.bytes += len(datos)
        self.bloques += 1
        self.t0 = t if self.t0 is None else self.t0
        self.t1 = t

    def kbit_s(self) -> float:
        if self.t0 is None or self.t1 == self.t0:
            return 0.0
        return self.bytes * 8 / (self.t1 - self.t0) / 1000


async def caudal_46j(segundos: float = 10.0, escaner=None,
                     cliente=None, reloj=time.monotonic):
    """Recibe notificaciones de 46j durante unos segundos."""
    if escaner is None or cliente is None:
        from bleak import BleakClient, BleakScanner
        escaner = escaner or BleakScanner
        cliente = cliente or BleakClient
    dispositivo = await buscar_45b(10.0, escaner)
    if dispositivo is None:
        raise RuntimeError("no se ve el servicio de 46j")
    cuenta = ContadorCaudal()
    async with cliente(dispositivo) as c:
        await c.start_notify(gatt.CAR_CAUDAL,
                             lambda _c, d: cuenta.anotar(bytes(d),
                                                         reloj()))
        await asyncio.sleep(segundos)
        await c.stop_notify(gatt.CAR_CAUDAL)
    return cuenta
