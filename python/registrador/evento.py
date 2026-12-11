"""El evento de 20 bytes del nodo 77a (espejo de evento.h).

  B tipo 0x52 · B versión 1 · B clase · B motivo · I secuencia
  I despertares · H error×100 · H rms en mg · H batería mV
  H tiempo despierto en ms         (little endian, sin relleno)
"""
from __future__ import annotations

import struct
from dataclasses import astuple, dataclass

FORMATO = "<BBBBIIHHHH"
TAMANO = struct.calcsize(FORMATO)          # 20
TIPO, VERSION = 0x52, 1
LATIDO, ANOMALIA, NORMAL = 0, 1, 2
ESPECTRO, NIVEL = 1, 2
CLASES = {LATIDO: "latido", ANOMALIA: "anomalia", NORMAL: "normal"}


@dataclass
class Evento:
    clase: int = LATIDO
    motivo: int = 0
    secuencia: int = 0
    despertares: int = 0
    error_cent: int = 0
    rms_mg: int = 0
    bateria_mv: int = 0
    activo_ms: int = 0
    tipo: int = TIPO
    version: int = VERSION

    def bytes(self) -> bytes:
        t = astuple(self)
        return struct.pack(FORMATO, t[8], t[9], *t[:8])


def leer(b: bytes) -> Evento:
    if len(b) != TAMANO:
        raise ValueError(f"{len(b)} bytes; un evento tiene {TAMANO}")
    tipo, ver, *resto = struct.unpack(FORMATO, b)
    if tipo != TIPO or ver != VERSION:
        raise ValueError("no es un evento del registrador")
    return Evento(*resto, tipo=tipo, version=ver)
