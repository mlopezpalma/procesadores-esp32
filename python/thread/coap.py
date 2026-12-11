"""Cliente CoAP para hablar con un nodo Thread desde el PC.

El PC llega al nodo por IPv6 a través del border router (OTBR): la
dirección es la ML-EID o la OMR del nodo (fd…), que se ve con
`ot-ctl` en el border router o en el monitor serie de 49d.
Recursos de 49d: GET luz -> "0"/"1", PUT luz "0"/"1", GET temp ->
"23.50" (texto, °C). CoAP: RFC 7252. Biblioteca: aiocoap 0.4.17.
"""
from __future__ import annotations

import asyncio

import aiocoap

PUERTO = 5683                     # puerto CoAP por defecto (RFC 7252)


def uri(host: str, recurso: str, puerto: int = PUERTO) -> str:
    """coap://[dirección IPv6]:puerto/recurso."""
    h = f"[{host}]" if ":" in host else host
    return f"coap://{h}:{puerto}/{recurso}"


async def pedir(ctx: aiocoap.Context, metodo, url: str,
                carga: bytes = b"", espera: float = 5.0):
    """Una petición confirmable con un límite de tiempo."""
    msg = aiocoap.Message(code=metodo, uri=url, payload=carga)
    resp = await asyncio.wait_for(ctx.request(msg).response, espera)
    return resp.code, resp.payload.decode(errors="replace")


async def leer_temp(host: str, puerto: int = PUERTO) -> float:
    ctx = await aiocoap.Context.create_client_context()
    try:
        cod, txt = await pedir(ctx, aiocoap.GET,
                               uri(host, "temp", puerto))
    finally:
        await ctx.shutdown()
    if not cod.is_successful():
        raise RuntimeError(f"GET temp: {cod}")
    return float(txt)


async def poner_luz(host: str, encendida: bool,
                    puerto: int = PUERTO) -> str:
    ctx = await aiocoap.Context.create_client_context()
    try:
        cod, txt = await pedir(ctx, aiocoap.PUT,
                               uri(host, "luz", puerto),
                               b"1" if encendida else b"0")
    finally:
        await ctx.shutdown()
    if cod != aiocoap.CHANGED:
        raise RuntimeError(f"PUT luz: {cod}")
    return txt


async def leer_rol(host: str, puerto: int = PUERTO) -> str:
    """GET rol del ejercicio 49.11: leader, router, child..."""
    ctx = await aiocoap.Context.create_client_context()
    try:
        cod, txt = await pedir(ctx, aiocoap.GET,
                               uri(host, "rol", puerto))
    finally:
        await ctx.shutdown()
    if not cod.is_successful():
        raise RuntimeError(f"GET rol: {cod}")
    return txt
