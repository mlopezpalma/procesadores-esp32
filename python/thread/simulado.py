"""Servidor CoAP que imita al nodo 49d (lámpara con sensor).

Sirve para probar el cliente sin radio: mismas rutas, mismos códigos
de respuesta y mismos formatos que el firmware de 49d.
"""
from __future__ import annotations

import aiocoap
import aiocoap.resource as recurso


class Luz(recurso.Resource):
    def __init__(self):
        super().__init__()
        self.estado = False

    async def render_get(self, peticion):
        return aiocoap.Message(payload=b"1" if self.estado else b"0")

    async def render_put(self, peticion):
        orden = peticion.payload.strip()[-1:]
        if orden not in (b"0", b"1"):
            return aiocoap.Message(code=aiocoap.BAD_REQUEST)
        self.estado = orden == b"1"
        return aiocoap.Message(code=aiocoap.CHANGED, payload=orden)


class Temperatura(recurso.Resource):
    def __init__(self, valor: float = 23.5):
        super().__init__()
        self.valor = valor

    async def render_get(self, peticion):
        return aiocoap.Message(payload=f"{self.valor:.2f}".encode())


class Rol(recurso.Resource):
    """Recurso del ejercicio 49.11 (solución 49-e11-lampara-rol)."""

    def __init__(self, rol: str = "router"):
        super().__init__()
        self.rol = rol

    async def render_get(self, peticion):
        return aiocoap.Message(payload=self.rol.encode())


async def arrancar(host: str = "::1", puerto: int = 5683):
    """Arranca el servidor; devuelve (contexto, recurso luz)."""
    sitio = recurso.Site()
    luz = Luz()
    sitio.add_resource(["luz"], luz)
    sitio.add_resource(["temp"], Temperatura())
    sitio.add_resource(["rol"], Rol())
    ctx = await aiocoap.Context.create_server_context(
        sitio, bind=(host, puerto))
    return ctx, luz
