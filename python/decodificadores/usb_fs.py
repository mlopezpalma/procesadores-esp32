"""USB full speed (12 Mbit/s) a nivel lógico: paquetes, NRZI,
relleno de bits, CRC5 y CRC16. Generador y decodificador.

Lo que dice la especificación USB 2.0 (capítulos 7 y 8):
  - J = D+ alto y D− bajo (reposo en full speed); K = al revés;
    SE0 = las dos líneas bajas.
  - NRZI: un 0 cambia de estado (J↔K); un 1 lo mantiene.
  - Relleno: tras seis unos seguidos se inserta un 0, para que haya
    un cambio al menos cada 7 bits y el receptor no pierda el reloj.
  - Paquete: SYNC (KJKJKJKK = bits 00000001), PID (4 bits y su
    complemento), campos, CRC y EOP (SE0 durante 2 bits y luego J).
  - Todo se envía con el bit menos significativo primero.
  - CRC5 de los tókenes: x⁵ + x² + 1; CRC16 de los datos:
    x¹⁶ + x¹⁵ + x² + 1. Parámetros como CRC-5/USB y CRC-16/USB del
    catálogo de CRC de Greg Cook (reveng).
Este módulo no modela niveles eléctricos ni tiempos de subida: solo
la secuencia de estados J, K y SE0 que vería un analizador lógico.
"""
from __future__ import annotations

from .base import Decodificador, Evento, Traza
from .senal import Cronograma

BAUDIOS = 12e6
PIDS = {"OUT": 0b0001, "IN": 0b1001, "SOF": 0b0101, "SETUP": 0b1101,
        "DATA0": 0b0011, "DATA1": 0b1011, "ACK": 0b0010,
        "NAK": 0b1010, "STALL": 0b1110}
NOMBRES = {v: k for k, v in PIDS.items()}
TOKENES = {"OUT", "IN", "SETUP"}
DATOS = {"DATA0", "DATA1"}
SYNC = [0, 0, 0, 0, 0, 0, 0, 1]


# ------------------------------------------------------------ CRC

def bits_lsb(datos: bytes) -> list[int]:
    """Bits de cada byte, el menos significativo primero."""
    return [(b >> k) & 1 for b in datos for k in range(8)]


def crc5(bits: list[int]) -> int:
    """CRC-5/USB de una lista de bits en orden de envío."""
    crc = 0x1F
    for b in bits:
        crc = (crc >> 1) ^ 0x14 if (crc ^ b) & 1 else crc >> 1
    return crc ^ 0x1F


def crc16(datos: bytes) -> int:
    """CRC-16/USB de los bytes de datos."""
    crc = 0xFFFF
    for b in bits_lsb(datos):
        crc = (crc >> 1) ^ 0xA001 if (crc ^ b) & 1 else crc >> 1
    return crc ^ 0xFFFF


# ------------------------------------------------- construir paquetes

def pid_byte(nombre: str) -> int:
    """PID de 4 bits y su complemento en los 4 bits altos."""
    p = PIDS[nombre]
    return p | ((~p & 0xF) << 4)


def token(nombre: str, direccion: int, endpoint: int) -> bytes:
    """OUT, IN o SETUP: dirección (7 bits), endpoint (4) y CRC5."""
    campo = (direccion & 0x7F) | ((endpoint & 0xF) << 7)
    c = crc5([(campo >> k) & 1 for k in range(11)])
    campo |= c << 11
    return bytes([pid_byte(nombre), campo & 0xFF, campo >> 8])


def sof(trama: int) -> bytes:
    """SOF: número de trama de 11 bits y CRC5 (uno cada 1 ms)."""
    campo = trama & 0x7FF
    campo |= crc5([(campo >> k) & 1 for k in range(11)]) << 11
    return bytes([pid_byte("SOF"), campo & 0xFF, campo >> 8])


def datos(nombre: str, carga: bytes) -> bytes:
    """DATA0 o DATA1 con su CRC16 (el byte bajo primero)."""
    c = crc16(carga)
    return bytes([pid_byte(nombre)]) + carga + bytes([c & 0xFF, c >> 8])


def handshake(nombre: str) -> bytes:
    """ACK, NAK o STALL: solo el PID."""
    return bytes([pid_byte(nombre)])


def rellenar(bits: list[int]) -> list[int]:
    """Inserta un 0 tras cada seis unos seguidos."""
    out, unos = [], 0
    for b in bits:
        out.append(b)
        unos = unos + 1 if b else 0
        if unos == 6:
            out.append(0)
            unos = 0
    return out


def nrzi(bits: list[int], inicial: str = "J") -> list[str]:
    """Estados J/K de la línea: un 0 cambia y un 1 mantiene."""
    estado, out = inicial, []
    for b in bits:
        if b == 0:
            estado = "K" if estado == "J" else "J"
        out.append(estado)
    return out


def senal_usb_fs(paquetes: list[bytes], fs: float, *,
                 error_reloj: float = 0.0, sin_relleno: tuple = (),
                 reposo_bits: int = 8) -> Traza:
    """Traza D+/D− de varios paquetes separados por reposo (J).

    error_reloj: el emisor va a 12 Mbit/s × (1 + error_reloj).
    sin_relleno: índices de paquetes que se envían sin relleno de
                 bits (fallo que el receptor debe detectar).
    """
    tb = 1 / (BAUDIOS * (1 + error_reloj))
    niveles = {"J": (1, 0), "K": (0, 1), "SE0": (0, 0)}
    cr = Cronograma({"D+": 1, "D-": 0})

    def estado(e: str, n_bits: float) -> None:
        dp, dm = niveles[e]
        cr.pon("D+", dp)
        cr.pon("D-", dm)
        cr.espera(n_bits * tb)

    cr.espera(reposo_bits * tb)
    for k, p in enumerate(paquetes):
        bits = SYNC + bits_lsb(p)
        if k not in sin_relleno:
            bits = rellenar(bits)
        for e in nrzi(bits):
            estado(e, 1)
        estado("SE0", 2)                 # EOP: dos bits de SE0...
        estado("J", reposo_bits)         # ...y vuelta a J (reposo)
    return cr.traza(fs)


# ------------------------------------------------------ decodificar

class DecodificadorUSBFS(Decodificador):
    """Paquetes USB full speed desde los canales D+ y D−."""

    nombre = "usb"
    canales = ("D+", "D-")

    def decodificar(self, traza: Traza) -> list[Evento]:
        self.comprobar_canales(traza)
        dp, dm = traza.canales["D+"], traza.canales["D-"]
        est = ["J" if (a, b) == (1, 0) else "K" if (a, b) == (0, 1)
               else "SE0" if (a, b) == (0, 0) else "SE1"
               for a, b in zip(dp, dm)]
        # tramos de estado constante: (estado, inicio, fin)
        tramos, ini = [], 0
        for i in range(1, len(est) + 1):
            if i == len(est) or est[i] != est[ini]:
                tramos.append((est[ini], ini, i))
                ini = i
        tb = traza.fs / BAUDIOS              # muestras por bit
        ev: list[Evento] = []
        i = 0
        while i < len(tramos):
            if tramos[i][0] != "K":          # un paquete empieza en K
                i += 1
                continue
            bits, j = [], i
            while j < len(tramos) and tramos[j][0] in ("J", "K"):
                n = max(1, round((tramos[j][2] - tramos[j][1]) / tb))
                bits += [0] + [1] * (n - 1)  # cambio y luego unos
                j += 1
            ini_t = tramos[i][1] / traza.fs
            fin_t = tramos[min(j, len(tramos) - 1)][2] / traza.fs
            if j == len(tramos) or tramos[j][0] != "SE0":
                ev.append(Evento(ini_t, fin_t, "paquete",
                                 error="paquete sin EOP (SE0)"))
                i = j
                continue
            ev.append(self._paquete(bits, ini_t, fin_t))
            i = j + 1
        return ev

    def _paquete(self, bits, ini, fin) -> Evento:
        """De los bits NRZI ya decodificados a un evento."""
        limpios, unos = [], 0
        k = 0
        while k < len(bits):
            b = bits[k]
            limpios.append(b)
            unos = unos + 1 if b else 0
            if unos == 6:
                k += 1
                if k < len(bits) and bits[k] == 1:
                    return Evento(ini, fin, "paquete",
                                  error="siete unos seguidos: falta "
                                  "el bit de relleno")
                unos = 0
            k += 1
        if limpios[:8] != SYNC:
            return Evento(ini, fin, "paquete", error="SYNC no válido")
        resto = limpios[8:]
        if len(resto) % 8 or not resto:
            return Evento(ini, fin, "paquete",
                          error=f"{len(resto)} bits tras SYNC: no son "
                          "bytes enteros")
        by = bytes(sum(resto[8 * n + q] << q for q in range(8))
                   for n in range(len(resto) // 8))
        pid = by[0]
        bajo, alto = pid & 0xF, pid >> 4
        if bajo ^ alto != 0xF or bajo not in NOMBRES:
            return Evento(ini, fin, "paquete", pid,
                          error="PID no válido (complemento malo)")
        nombre = NOMBRES[pid & 0xF]
        extra: dict = {"pid": nombre, "bytes": by}
        error = None
        if nombre in TOKENES or nombre == "SOF":
            if len(by) != 3:
                error = f"tóken de {len(by)} bytes (deben ser 3)"
            else:
                campo = by[1] | (by[2] << 8)
                c = crc5([(campo >> q) & 1 for q in range(11)])
                if c != campo >> 11:
                    error = "CRC5 mala"
                if nombre == "SOF":
                    extra["trama"] = campo & 0x7FF
                else:
                    extra["direccion"] = campo & 0x7F
                    extra["endpoint"] = (campo >> 7) & 0xF
        elif nombre in DATOS:
            carga = by[1:-2]
            extra["datos"] = carga
            if len(by) < 3:
                error = "paquete de datos sin CRC16"
            elif crc16(carga) != by[-2] | (by[-1] << 8):
                error = "CRC16 mala"
        elif len(by) != 1:
            error = "handshake con bytes de más"
        return Evento(ini, fin, "paquete", pid, error, extra)
