"""Transporte BLE (bleak 3.1.0) con el periférico de 45b.

Reutiliza ble/gatt.py (UUID del servicio propio y formato de la
temperatura, sint16 en 0,01 °C) y ble/cliente.py (buscar_45b). La
radio queda detrás de BleakScanner y BleakClient, que las pruebas
sustituyen por clases falsas. Como en CoAP, bleak es asíncrono: el
transporte corre su bucle de asyncio en un hilo.
"""
from __future__ import annotations

import asyncio
import threading
import time

from ble import gatt                     # capítulos 45 y 46
from ble.cliente import buscar_45b

from .mensajes import Medida, Orden, Respuesta
from .transporte import Transporte


class TransporteBle(Transporte):
    nombre = "ble"

    def __init__(self, direccion: str = "auto", escaner=None,
                 cliente=None, plazo: float = 10.0):
        super().__init__()
        self.direccion, self.plazo = direccion, plazo
        self.escaner, self.cliente_cls = escaner, cliente
        self.bucle = asyncio.new_event_loop()
        self.c = None
        self.t0 = time.monotonic()
        self.led = False

    def abrir(self) -> "TransporteBle":
        threading.Thread(target=self.bucle.run_forever,
                         daemon=True).start()
        asyncio.run_coroutine_threadsafe(
            self._conectar(), self.bucle).result(self.plazo + 5)
        return self

    async def _conectar(self) -> None:
        if self.escaner is None or self.cliente_cls is None:
            from bleak import BleakClient, BleakScanner
            self.escaner = self.escaner or BleakScanner
            self.cliente_cls = self.cliente_cls or BleakClient
        if self.direccion == "auto":
            disp = await buscar_45b(self.plazo, self.escaner)
            if disp is None:
                raise RuntimeError("no se ve el servicio de 45b")
        else:
            disp = self.direccion
        self.c = self.cliente_cls(disp)
        await self.c.connect()
        await self.c.start_notify(gatt.CAR_TEMP, self._notificacion)

    def _notificacion(self, _car, datos: bytearray) -> None:
        temp = gatt.temperatura(bytes(datos))
        t_ms = int((time.monotonic() - self.t0) * 1000)
        self._entregar(Medida(t_ms, temp, self.led, id="45b"))

    def enviar(self, orden: Orden, plazo: float = 5.0) -> Respuesta:
        if orden.codigo != "led":
            raise NotImplementedError("45b solo tiene el LED")
        futuro = asyncio.run_coroutine_threadsafe(
            self.c.write_gatt_char(gatt.CAR_LED, bytes([orden.valor]),
                                   response=True), self.bucle)
        futuro.result(plazo)           # escritura con confirmación
        self.led = bool(orden.valor)
        return Respuesta(True, f"ok led {orden.valor}")

    def cerrar(self) -> None:
        super().cerrar()
        if self.c:
            asyncio.run_coroutine_threadsafe(
                self.c.disconnect(), self.bucle).result(5)
        self.bucle.call_soon_threadsafe(self.bucle.stop)
