"""Decodificador I2C: de SDA/SCL a START, dirección, datos y ACK.

Reglas del bus (NXP UM10204):
  - SDA solo cambia con SCL a 0;
  - SDA que baja con SCL a 1 es un START; si sube, un STOP;
  - cada bit se lee en el flanco de subida de SCL y se da por
    bueno en el de bajada (antes de un STOP o de un START
    repetido, SCL sube sin que haya bit);
  - cada byte lleva un noveno bit: 0 = ACK, 1 = NACK;
  - el primer byte tras un START es la dirección y el bit R/W;
    si empieza por 11110, la dirección es de 10 bits.

Errores que señala: dirección sin ACK (nadie responde), byte
escrito rechazado con NACK, byte cortado por un START o STOP,
transacción sin STOP al final de la captura. También anota el
estiramiento de reloj (clock stretching), que no es un error.
"""
from __future__ import annotations

from .base import Decodificador, Evento, Traza


class DecodificadorI2C(Decodificador):
    """I2C con direcciones de 7 y 10 bits."""

    nombre = "i2c"
    canales = ("SDA", "SCL")

    def __init__(self, umbral_estiramiento: float = 2.0) -> None:
        # un nivel bajo de SCL más largo que este múltiplo de la
        # mediana se anota como estiramiento de reloj
        self.umbral = umbral_estiramiento

    def decodificar(self, traza: Traza) -> list[Evento]:
        self.comprobar_canales(traza)
        sda, scl = traza.canales["SDA"], traza.canales["SCL"]
        ev: list[Evento] = []
        bits: list[int] = []
        pendiente = None    # SDA leído en la subida de SCL
        t_sub = 0.0
        t_byte = 0.0
        en_trans = False
        n_byte = 0          # bytes desde el último START
        lectura = False
        diez = False
        bajadas: list[tuple[int, int]] = []   # SCL a 0: (ini, fin)
        i_baja = None
        for i in range(1, len(sda)):
            a0, a1 = sda[i - 1], sda[i]
            c0, c1 = scl[i - 1], scl[i]
            t = traza.t(i)
            if c0 == 0 and c1 == 1:
                pendiente, t_sub = a1, t
                if i_baja is not None:
                    bajadas.append((i_baja, i))
            if c0 == 1 and c1 == 1 and a0 != a1:
                pendiente = None
                if bits:            # START/STOP en mitad de un byte
                    ev.append(Evento(t_byte, t, "byte", error=(
                        f"byte cortado tras {len(bits)} bits")))
                    bits = []
                if a1 == 0:
                    tipo = "start-repetido" if en_trans else "start"
                    ev.append(Evento(t, t, tipo))
                    en_trans, n_byte, diez = True, 0, False
                else:
                    ev.append(Evento(t, t, "stop"))
                    en_trans = False
                continue
            if not (c0 == 1 and c1 == 0):
                continue
            i_baja = i
            if pendiente is None or not en_trans:
                continue
            if not bits:
                t_byte = t_sub
            bits.append(pendiente)
            pendiente = None
            if len(bits) < 9:
                continue
            valor = int("".join(map(str, bits[:8])), 2)
            ack = bits[8] == 0
            bits = []
            n_byte += 1
            extra = {"ack": ack}
            if n_byte == 1:
                lectura = bool(valor & 1)
                diez = (valor >> 3) == 0b11110
                extra["rw"] = "L" if lectura else "E"
                dire = (valor >> 1) & 0b11 if diez else valor >> 1
                err = None if ack else (
                    f"sin ACK: nadie responde en 0x{dire:02X}")
                tipo = "direccion-alta" if diez else "direccion"
                ev.append(Evento(t_byte, t, tipo, dire, err, extra))
            elif n_byte == 2 and diez and not lectura:
                alta = ev[-1].valor if ev[-1].valor is not None else 0
                dire = (alta << 8) | valor
                err = None if ack else (
                    f"sin ACK: nadie responde en 0x{dire:03X}")
                ev.append(Evento(t_byte, t, "direccion", dire,
                                 err, extra))
            else:
                # en lectura, el NACK del maestro marca el último byte
                err = None if (ack or lectura) else (
                    "NACK: el esclavo rechaza el byte")
                ev.append(Evento(t_byte, t, "dato", valor, err, extra))
        if en_trans:
            ev.append(Evento(traza.duracion, traza.duracion, "stop",
                             error="transacción sin STOP"))
        ev += self._estiramientos(traza, bajadas)
        ev.sort(key=lambda e: e.inicio)
        return ev

    def _estiramientos(self, traza, bajadas) -> list[Evento]:
        if len(bajadas) < 4:
            return []
        largos = sorted(f - i for i, f in bajadas)
        mediana = largos[len(largos) // 2]
        return [Evento(traza.t(i), traza.t(f), "estiramiento",
                       extra={"us": (f - i) / traza.fs * 1e6})
                for i, f in bajadas if f - i > self.umbral * mediana]
