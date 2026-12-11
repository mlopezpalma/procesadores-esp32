"""Espejo en Python de pasarela.h (proyecto 77b): repetidos, perdidos
y nodos callados, y el JSON que se publica por MQTT."""
from __future__ import annotations

from dataclasses import dataclass

from .evento import CLASES, TAMANO, TIPO, VERSION, leer

MAX_NODOS = 16
NUEVO, REPETIDO, LLENA, MALO = range(4)
BASE = "libro/registrador/"
U32 = 0xFFFFFFFF


@dataclass
class Nodo:
    mac: bytes
    secuencia: int = 0
    ultimo_ms: int = 0
    recibidos: int = 0
    perdidos: int = 0
    repetidos: int = 0
    callado: bool = False

    @property
    def nombre(self) -> str:
        return self.mac.hex()


class Tabla:
    def __init__(self):
        self.nodos: list[Nodo] = []

    def recibir(self, mac: bytes, d: bytes, ahora: int):
        if len(d) != TAMANO or d[0] != TIPO or d[1] != VERSION:
            return MALO, None
        e = leer(d)
        x = next((n for n in self.nodos if n.mac == mac), None)
        if x is None:
            if len(self.nodos) == MAX_NODOS:
                return LLENA, None
            x = Nodo(mac, secuencia=(e.secuencia - 1) & U32)
            self.nodos.append(x)
        x.ultimo_ms, x.callado = ahora, False
        if e.secuencia == x.secuencia:
            x.repetidos += 1
            return REPETIDO, x
        if e.secuencia > (x.secuencia + 1) & U32:
            x.perdidos += e.secuencia - x.secuencia - 1
        x.secuencia = e.secuencia
        x.recibidos += 1
        return NUEVO, x

    def callado(self, ahora: int, limite_ms: int) -> Nodo | None:
        for x in self.nodos:
            silencio = (ahora - x.ultimo_ms) & U32
            if not x.callado and silencio > limite_ms:
                x.callado = True
                return x
        return None


def json_evento(d: bytes, rssi: int, x: Nodo) -> str:
    """Mismo texto que jsonEvento() de pasarela.h."""
    e = leer(d)
    return (f'{{"clase":"{CLASES[e.clase]}","motivo":{e.motivo},'
            f'"n":{e.secuencia},"desp":{e.despertares},'
            f'"error":{e.error_cent / 100:.2f},"rms_mg":{e.rms_mg},'
            f'"bat_mv":{e.bateria_mv},"activo_ms":{e.activo_ms},'
            f'"rssi":{rssi},"perdidos":{x.perdidos}}}')


def tema(x: Nodo, sub: str) -> str:
    return f"{BASE}{x.nombre}/{sub}"
