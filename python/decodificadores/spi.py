"""Decodificador SPI: de CS/SCLK/MOSI/MISO a palabras.

Con CS activo (a 0), cada flanco de captura del reloj lee un bit
de MOSI y otro de MISO. El flanco de captura depende del modo:

  modo  CPOL  CPHA  reposo de SCLK  captura en
   0     0     0        0            subida
   1     0     1        0            bajada
   2     1     0        1            bajada
   3     1     1        1            subida

Errores que señala: CS que sube a mitad de palabra, reloj en
reposo distinto de CPOL al bajar CS (modo mal configurado) y
transacción sin cerrar al final de la captura.
"""
from __future__ import annotations

from .base import Decodificador, Evento, Traza


class DecodificadorSPI(Decodificador):
    """SPI de 4 hilos con CS activo a nivel bajo."""

    nombre = "spi"
    canales = ("CS", "SCLK", "MOSI", "MISO")

    def __init__(self, modo: int = 0, *, bits: int = 8,
                 msb_primero: bool = True) -> None:
        if modo not in (0, 1, 2, 3):
            raise ValueError("modo SPI: 0, 1, 2 o 3")
        self.cpol, self.cpha = modo >> 1, modo & 1
        self.bits = bits
        self.msb_primero = msb_primero

    def decodificar(self, traza: Traza) -> list[Evento]:
        self.comprobar_canales(traza)
        cs, sck = traza.canales["CS"], traza.canales["SCLK"]
        mosi, miso = traza.canales["MOSI"], traza.canales["MISO"]
        # captura en subida si CPOL == CPHA (modos 0 y 3)
        sube = self.cpol == self.cpha
        ev: list[Evento] = []
        bo: list[int] = []
        bi: list[int] = []
        t_pal = 0.0
        activo = cs[0] == 0
        for i in range(1, len(cs)):
            t = traza.t(i)
            if cs[i - 1] == 1 and cs[i] == 0:
                activo, bo, bi = True, [], []
                err = None
                if sck[i] != self.cpol:
                    err = (f"SCLK en reposo a {sck[i]}: no es CPOL="
                           f"{self.cpol}, ¿modo equivocado?")
                ev.append(Evento(t, t, "cs-baja", error=err))
                continue
            if cs[i - 1] == 0 and cs[i] == 1:
                if bo:
                    ev.append(Evento(t_pal, t, "palabra", error=(
                        f"CS subió tras {len(bo)} de "
                        f"{self.bits} bits")))
                activo, bo, bi = False, [], []
                ev.append(Evento(t, t, "cs-sube"))
                continue
            if not activo:
                continue
            flanco = (sck[i - 1], sck[i]) == ((0, 1) if sube
                                              else (1, 0))
            if not flanco:
                continue
            if not bo:
                t_pal = t
            bo.append(mosi[i])
            bi.append(miso[i])
            if len(bo) == self.bits:
                ev.append(Evento(t_pal, t, "palabra",
                                 self._valor(bo), None,
                                 {"miso": self._valor(bi)}))
                bo, bi = [], []
        if activo:
            ev.append(Evento(traza.duracion, traza.duracion,
                             "cs-sube", error="CS no sube al final"))
        return ev

    def _valor(self, bits: list[int]) -> int:
        if not self.msb_primero:
            bits = bits[::-1]
        return int("".join(map(str, bits)), 2)


def miso_de(eventos: list[Evento]) -> bytes:
    """Bytes recibidos por MISO en las palabras correctas."""
    return bytes(e.extra["miso"] for e in eventos
                 if e.tipo == "palabra" and not e.error)
