"""TM1637: generador de señal y decodificador (capítulo 33).

El TM1637 usa dos hilos, CLK y DIO, con reglas parecidas a I2C:
  - reposo con las dos líneas a 1 (pull-up);
  - START: DIO baja con CLK a 1; STOP: DIO sube con CLK a 1;
  - DIO solo cambia con CLK a 0 y se lee en la subida de CLK;
  - cada byte lleva un noveno pulso en el que el TM1637 tira DIO
    a 0 (ACK).
Dos diferencias con I2C: no hay dirección (en el bus solo hay un
TM1637) y los bits van del menos significativo al más (LSB primero).

Cada trama empieza con una orden en el primer byte:
  0x40-0x4F  orden de datos (0x40: dirección autoincremental,
             0x44: dirección fija);
  0xC0-0xC5  orden de dirección, seguida de los bytes de los dígitos;
  0x80-0x8F  control de la pantalla (bit 3 = encendida, bits 0-2 =
             brillo).

Errores que señala el decodificador: byte sin ACK (el TM1637 no
contesta), byte cortado por un START o un STOP, dirección de dígito
fuera de 0-5 y trama sin STOP al final de la captura.
"""
from __future__ import annotations

from .base import Decodificador, Evento, Traza
from .senal import Cronograma

DATOS_AUTO = 0x40
DATOS_FIJA = 0x44
DIRECCION = 0xC0
CONTROL = 0x80

# Segmentos de cada cifra: bit 0 = a ... bit 6 = g, bit 7 = punto
SEGMENTOS = [0x3F, 0x06, 0x5B, 0x4F, 0x66, 0x6D, 0x7D, 0x07, 0x7F, 0x6F]


def tramas_mostrar(digitos: bytes, brillo: int = 7,
                   desde: int = 0) -> list[bytes]:
    """Las tres tramas que muestran `digitos` (bytes de segmentos)."""
    return [bytes([DATOS_AUTO]),
            bytes([DIRECCION | desde]) + bytes(digitos),
            bytes([CONTROL | 0x08 | (brillo & 7)])]


def senal_tm1637(tramas: list[bytes], frecuencia: float, fs: float, *,
                 sin_ack_en: tuple[int, int] | None = None,
                 cortar: tuple[int, int] | None = None,
                 jitter: float = 0.0, semilla: int = 0) -> Traza:
    """Traza CLK/DIO de varias tramas TM1637.

    frecuencia:  frecuencia de CLK (Hz).
    sin_ack_en:  (trama, byte) en el que el TM1637 no tira DIO a 0.
    cortar:      (trama, bits): la trama termina con un STOP tras
                 ese número de bits del primer byte.
    """
    T = 1.0 / frecuencia
    cr = Cronograma({"CLK": 1, "DIO": 1})

    def bit(b: int) -> None:
        cr.espera(T / 4)
        cr.pon("DIO", b)
        cr.espera(T / 4)
        cr.pon("CLK", 1)
        cr.espera(T / 2)
        cr.pon("CLK", 0)

    def stop() -> None:
        cr.espera(T / 4)
        cr.pon("DIO", 0)
        cr.espera(T / 4)
        cr.pon("CLK", 1)
        cr.espera(T / 2)
        cr.pon("DIO", 1)
        cr.espera(T)

    cr.espera(T)
    for nt, trama in enumerate(tramas):
        cr.pon("DIO", 0)                 # START: DIO baja con CLK a 1
        cr.espera(T / 2)
        cr.pon("CLK", 0)
        for nb, v in enumerate(trama):
            limite = 8
            if cortar and cortar[0] == nt and nb == 0:
                limite = cortar[1]
            for k in range(limite):      # LSB primero
                bit((v >> k) & 1)
            if limite < 8:
                break
            bit(1 if sin_ack_en == (nt, nb) else 0)   # ACK del TM1637
        stop()
    return cr.traza(fs, jitter=jitter, semilla=semilla)


class DecodificadorTM1637(Decodificador):
    """Órdenes del TM1637 a partir de CLK y DIO."""

    nombre = "tm1637"
    canales = ("CLK", "DIO")

    def decodificar(self, traza: Traza) -> list[Evento]:
        self.comprobar_canales(traza)
        clk, dio = traza.canales["CLK"], traza.canales["DIO"]
        ev: list[Evento] = []
        bits: list[int] = []
        pendiente = None
        t_sub = t_byte = 0.0
        en_trama = False
        n_byte = 0
        direccion = None
        for i in range(1, len(clk)):
            c0, c1 = clk[i - 1], clk[i]
            d0, d1 = dio[i - 1], dio[i]
            t = traza.t(i)
            if c0 == 0 and c1 == 1:
                pendiente, t_sub = d1, t
            if c0 == 1 and c1 == 1 and d0 != d1:     # condición
                pendiente = None
                if bits:
                    ev.append(Evento(t_byte, t, "byte", error=(
                        f"byte cortado tras {len(bits)} bits")))
                    bits = []
                if d1 == 0:
                    ev.append(Evento(t, t, "start"))
                    en_trama, n_byte, direccion = True, 0, None
                else:
                    ev.append(Evento(t, t, "stop"))
                    en_trama = False
                continue
            if not (c0 == 1 and c1 == 0) or pendiente is None \
                    or not en_trama:
                continue
            if not bits:
                t_byte = t_sub
            bits.append(pendiente)
            pendiente = None
            if len(bits) < 9:
                continue
            # LSB primero: el bit k-ésimo recibido pesa 2^k
            valor = sum(b << k for k, b in enumerate(bits[:8]))
            ack = bits[8] == 0
            bits = []
            n_byte += 1
            err = None if ack else "sin ACK: el TM1637 no contesta"
            if n_byte == 1:
                tipo, extra = self._orden(valor)
                if tipo == "direccion":
                    direccion = valor & 0x0F
                    if direccion > 5 and not err:
                        err = (f"dirección de dígito {direccion}"
                               " fuera de 0-5")
                ev.append(Evento(t_byte, t, tipo, valor, err, extra))
            else:
                extra = {"ack": ack}
                if direccion is not None:
                    extra["digito"] = direccion
                    direccion += 1
                ev.append(Evento(t_byte, t, "dato", valor, err, extra))
        if en_trama:
            ev.append(Evento(traza.duracion, traza.duracion, "stop",
                             error="trama sin STOP"))
        return ev

    @staticmethod
    def _orden(v: int) -> tuple[str, dict]:
        if v & 0xF0 == 0x40:
            return "orden-datos", {"fija": bool(v & 0x04)}
        if v & 0xF0 == 0xC0:
            return "direccion", {}
        if v & 0xF0 == 0x80:
            return "control", {"encendida": bool(v & 0x08),
                               "brillo": v & 0x07}
        return "orden", {"desconocida": True}


def digitos_de(eventos: list[Evento]) -> dict[int, int]:
    """Último valor de segmentos escrito en cada dígito."""
    return {e.extra["digito"]: e.valor for e in eventos
            if e.tipo == "dato" and "digito" in e.extra and not e.error}
