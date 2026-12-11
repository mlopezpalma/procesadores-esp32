"""Transporte CoAP (aiocoap 0.4.17) con los recursos de 49d.

CoAP es «HTTP para dispositivos pequeños» sobre UDP (RFC 7252,
capítulo 49): GET temp devuelve «23.50» y PUT luz «1» enciende.
Reutiliza uri() y pedir() de thread/coap.py. aiocoap es asíncrono:
el transporte corre su propio bucle de asyncio en un hilo y las
órdenes se le pasan con run_coroutine_threadsafe.
"""
from __future__ import annotations

import asyncio
import threading
import time

import aiocoap

from thread.coap import pedir, uri       # capítulo 49

from .mensajes import Medida, Orden, Respuesta
from .transporte import Transporte


class TransporteCoap(Transporte):
    nombre = "coap"

    def __init__(self, host: str, puerto: int = 5683,
                 periodo: float = 1.0):
        super().__init__()
        self.host, self.puerto, self.periodo = host, puerto, periodo
        self.bucle = asyncio.new_event_loop()
        self.ctx: aiocoap.Context | None = None
        self.t0 = time.monotonic()
        self.led = False

    def abrir(self) -> "TransporteCoap":
        threading.Thread(target=self.bucle.run_forever,
                         daemon=True).start()
        asyncio.run_coroutine_threadsafe(self._iniciar(),
                                         self.bucle).result(5)
        return self

    async def _iniciar(self) -> None:
        self.ctx = await aiocoap.Context.create_client_context()
        self.bucle.create_task(self._sondear())

    async def _sondear(self) -> None:
        url = uri(self.host, "temp", self.puerto)
        while not self._parar.is_set():
            try:
                cod, txt = await pedir(self.ctx, aiocoap.GET, url, b"",
                                       espera=3.0)
                if cod.is_successful():
                    t_ms = int((time.monotonic() - self.t0) * 1000)
                    self._entregar(Medida(t_ms, float(txt), self.led,
                                          id=self.host))
            except (asyncio.TimeoutError, ValueError, OSError,
                    aiocoap.error.Error):
                pass                   # nodo dormido o ruta caída
            await asyncio.sleep(self.periodo)

    def enviar(self, orden: Orden, plazo: float = 5.0) -> Respuesta:
        if orden.codigo != "led":
            raise NotImplementedError("49d solo tiene el recurso luz")
        carga = b"1" if orden.valor else b"0"
        futuro = asyncio.run_coroutine_threadsafe(
            pedir(self.ctx, aiocoap.PUT, uri(self.host, "luz",
                                              self.puerto), carga,
                  espera=plazo), self.bucle)
        cod, txt = futuro.result(plazo + 1)
        ok = cod == aiocoap.CHANGED
        if ok:
            self.led = bool(orden.valor)
        return Respuesta(ok, f"{'ok' if ok else 'error'} luz {txt}")

    def cerrar(self) -> None:
        super().cerrar()
        if self.ctx:
            asyncio.run_coroutine_threadsafe(self.ctx.shutdown(),
                                             self.bucle).result(5)
        self.bucle.call_soon_threadsafe(self.bucle.stop)
