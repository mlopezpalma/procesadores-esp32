"""Lector de streaming MJPEG (multipart/x-mixed-replace).

Cada parte llega así: «--frontera», cabeceras, línea vacía y el JPEG
de Content-Length bytes. partes() las separa de cualquier flujo de
bytes (un socket HTTP o un archivo), así que se prueba sin la placa.
"""
from __future__ import annotations

import re
import urllib.request
from typing import BinaryIO, Iterator


def frontera_de(tipo: str) -> bytes:
    """De la cabecera Content-Type saca la frontera, sin comillas."""
    m = re.search(r'boundary="?([^";]+)"?', tipo)
    if not m:
        raise ValueError(f"sin frontera en {tipo!r}")
    return m.group(1).encode()


def partes(flujo: BinaryIO, frontera: bytes) -> Iterator[bytes]:
    """Devuelve el cuerpo de cada parte (un JPEG) según llega."""
    marca = b"--" + frontera
    while True:
        linea = flujo.readline()
        if not linea:
            return                           # fin del flujo
        if not linea.strip().startswith(marca):
            continue                         # CRLF entre partes
        largo = None
        while True:                          # cabeceras de la parte
            cab = flujo.readline()
            if cab in (b"\r\n", b"\n", b""):
                break
            nombre, _, valor = cab.decode("latin-1").partition(":")
            if nombre.strip().lower() == "content-length":
                largo = int(valor)
        if largo is None:
            raise ValueError("parte sin Content-Length")
        cuerpo = flujo.read(largo)
        if len(cuerpo) < largo:
            return
        yield cuerpo


def abrir(url: str, segundos: float = 10.0) -> Iterator[bytes]:
    """Abre la URL del stream y devuelve sus JPEG uno tras otro."""
    r = urllib.request.urlopen(url, timeout=segundos)
    yield from partes(r, frontera_de(r.headers["Content-Type"]))
