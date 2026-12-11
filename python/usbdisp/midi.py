"""Mensajes MIDI y paquetes USB-MIDI del proyecto 56e (capítulo 56).

Por USB, cada mensaje MIDI viaja en un paquete de 4 bytes: el
primero lleva el número de cable (4 bits altos) y el Code Index
Number, CIN (4 bits bajos), que dice cuántos bytes MIDI siguen
(USB Device Class Definition for MIDI Devices 1.0, tabla 4-1).
El PC entrega a los programas el flujo MIDI normal; en Linux, por
ejemplo, el dispositivo crudo /dev/snd/midiC1D0:
    python -m usbdisp.midi /dev/snd/midiC1D0
"""
from __future__ import annotations

import sys

# bytes de datos según los 4 bits altos del estado (MIDI 1.0)
DATOS = {0x80: 2, 0x90: 2, 0xA0: 2, 0xB0: 2, 0xC0: 1, 0xD0: 1,
         0xE0: 2}
NOMBRES = {0x80: "nota off", 0x90: "nota on", 0xA0: "presión poli",
           0xB0: "control", 0xC0: "programa", 0xD0: "presión canal",
           0xE0: "pitch bend"}


def mensaje(estado: int, d: list[int]) -> dict:
    tipo, canal = estado & 0xF0, (estado & 0x0F) + 1
    m = {"tipo": NOMBRES[tipo], "canal": canal}
    if tipo == 0x90 and d[1] == 0:
        m["tipo"] = "nota off"        # nota on con velocidad 0
    if tipo in (0x80, 0x90, 0xA0):
        m.update(nota=d[0], valor=d[1])
    elif tipo == 0xB0:
        m.update(control=d[0], valor=d[1])
    elif tipo in (0xC0, 0xD0):
        m["valor"] = d[0]
    else:                             # 14 bits, primero el byte bajo
        m["valor"] = (d[1] << 7 | d[0]) - 8192
    return m


class Flujo:
    """Decodifica un flujo MIDI con «running status»: si llega un
    dato sin estado delante, vale el último estado de canal. Guarda
    el estado entre llamadas: los mensajes pueden llegar partidos."""

    def __init__(self) -> None:
        self.estado: int | None = None
        self.pend: list[int] = []

    def anadir(self, datos: bytes) -> list[dict]:
        salida = []
        for b in datos:
            if b >= 0xF8:
                continue              # tiempo real: no rompe nada
            if b & 0x80:
                self.estado = b if b < 0xF0 else None
                self.pend = []
                continue
            if self.estado is None:
                continue              # dato suelto: se descarta
            self.pend.append(b)
            if len(self.pend) == DATOS[self.estado & 0xF0]:
                salida.append(mensaje(self.estado, self.pend))
                self.pend = []
        return salida


def flujo(datos: bytes) -> list[dict]:
    return Flujo().anadir(datos)


def paquete_usb(p: bytes) -> dict:
    """Paquete USB-MIDI de 4 bytes (como midiEventPacket_t)."""
    if len(p) != 4:
        raise ValueError("un paquete USB-MIDI tiene 4 bytes")
    cable, cin = p[0] >> 4, p[0] & 0x0F
    if cin != p[1] >> 4 or cin < 0x8:
        raise ValueError(f"CIN {cin:X} no es un mensaje de canal")
    m = mensaje(p[1], list(p[2:2 + DATOS[p[1] & 0xF0]]))
    m["cable"] = cable
    return m


def a_usb(estado: int, *datos: int, cable: int = 0) -> bytes:
    """Mensaje de canal -> paquete USB-MIDI."""
    d = list(datos) + [0] * (2 - len(datos))
    return bytes([cable << 4 | estado >> 4, estado, *d])


def main(argv: list[str] | None = None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    if not argv:
        print(__doc__)
        return 1
    decod = Flujo()
    with open(argv[0], "rb", buffering=0) as f:
        while True:
            for m in decod.anadir(f.read(64)):
                print(m)


if __name__ == "__main__":
    sys.exit(main())
