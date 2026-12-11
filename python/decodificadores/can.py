"""CAN 2.0 (TWAI): tramas, relleno de bits, CRC-15 y decodificador.

Se observa la patilla RX del transceptor: 0 = dominante, 1 =
recesivo (bus en reposo). Una trama de datos (Bosch, CAN 2.0):

  SOF(0) | identificador 11 bits | RTR | IDE(0) | r0 | DLC 4 |
  datos 0-8 bytes | CRC 15 | del. CRC(1) | ACK | del. ACK(1) |
  EOF 7 × 1

La trama extendida cambia el principio: identificador A (11 bits),
SRR(1), IDE(1), identificador B (18 bits), RTR, r1, r0. Desde el
SOF hasta el final del CRC se aplica el relleno: tras cinco bits
iguales, el emisor mete uno contrario, que el receptor quita. Así
nunca hay más de cinco bits iguales y siempre hay flancos para
resincronizar el reloj.

Errores que señala: relleno (seis bits iguales), CRC distinto del
calculado, forma (un delimitador o el EOF dominante), falta de ACK
y la bandera de error que envían los nodos tras un error.
"""
from __future__ import annotations

from dataclasses import dataclass

from .base import Decodificador, Evento, Traza
from .senal import Cronograma

POLI_CRC15 = 0x4599     # x¹⁵+x¹⁴+x¹⁰+x⁸+x⁷+x⁴+x³+1


@dataclass
class TramaCAN:
    """Una trama de datos (o remota, con rtr=True)."""

    id: int
    datos: bytes = b""
    extendida: bool = False
    rtr: bool = False
    dlc: int | None = None          # por defecto, len(datos)


def crc15(bits: list[int]) -> int:
    """CRC de CAN: registro de 15 bits, valor inicial 0, bit a bit
    desde el SOF hasta el último bit de datos (sin relleno)."""
    crc = 0
    for b in bits:
        sale = ((crc >> 14) & 1) ^ b
        crc = (crc << 1) & 0x7FFF
        if sale:
            crc ^= POLI_CRC15
    return crc


def _num(v: int, n: int) -> list[int]:
    return [(v >> k) & 1 for k in range(n - 1, -1, -1)]


def bits_sin_relleno(t: TramaCAN) -> list[int]:
    """SOF ... datos, sin relleno y sin CRC."""
    dlc = len(t.datos) if t.dlc is None else t.dlc
    if t.extendida:
        b = [0] + _num(t.id >> 18, 11) + [1, 1] \
            + _num(t.id & 0x3FFFF, 18) + [int(t.rtr), 0, 0]
    else:
        b = [0] + _num(t.id, 11) + [int(t.rtr), 0, 0]
    b += _num(dlc, 4)
    if not t.rtr:
        for byte in t.datos:
            b += _num(byte, 8)
    return b


def rellenar(bits: list[int]) -> tuple[list[int], list[int]]:
    """Mete un bit contrario tras cada cinco iguales. Devuelve los
    bits rellenados y las posiciones de los bits de relleno."""
    out: list[int] = []
    pos: list[int] = []
    racha, ultimo = 0, None
    for b in bits:
        out.append(b)
        racha = racha + 1 if b == ultimo else 1
        ultimo = b
        if racha == 5:
            pos.append(len(out))
            out.append(1 - b)
            ultimo, racha = 1 - b, 1
    return out, pos


def bits_trama(t: TramaCAN, *, ack: bool = True,
               crc_malo: bool = False) -> list[int]:
    """Todos los bits de la trama tal como van por el bus,
    incluidos los de relleno, el ACK y el EOF."""
    base = bits_sin_relleno(t)
    crc = crc15(base) ^ (1 if crc_malo else 0)
    relleno, _ = rellenar(base + _num(crc, 15))
    return relleno + [1, 0 if ack else 1, 1] + [1] * 7


def longitud_trama(n_datos: int, extendida: bool = False,
                   peor: bool = True) -> int:
    """Bits de una trama de datos con su espacio entre tramas (3).

    Sin relleno: 47 bits la estándar y 67 la extendida, más 8 por
    byte. En el peor caso, el relleno añade un bit por cada cuatro
    de la zona rellenable (tras el primer relleno, cada cuatro bits
    iguales más fuerzan otro), es decir, ⌊(n - 1)/4⌋ con n los bits
    desde el SOF hasta el CRC.
    """
    fijos = 67 if extendida else 47
    n_rellenable = (39 if extendida else 19) + 8 * n_datos + 15
    total = fijos + 8 * n_datos
    if peor:
        total += (n_rellenable - 1) // 4
    return total


def arbitraje(tramas: list[TramaCAN]) -> tuple[int, int]:
    """Quién gana el bus si todas empiezan a la vez.

    El bus es un AND cableado: basta un dominante (0) para que el
    bus sea 0. Cada nodo compara lo que envía con lo que lee; el
    que envía 1 y lee 0 pierde y pasa a escuchar. Devuelve el
    índice del ganador y el bit (contado desde el SOF, sin relleno)
    en el que se retiró el último perdedor."""
    secuencias = [bits_sin_relleno(t) for t in tramas]
    vivos = list(range(len(tramas)))
    ultimo_bit = 0
    for k in range(max(len(s) for s in secuencias)):
        bus = min(secuencias[i][k] for i in vivos)
        perdedores = [i for i in vivos if secuencias[i][k] != bus]
        if perdedores:
            ultimo_bit = k
        vivos = [i for i in vivos if secuencias[i][k] == bus]
        if len(vivos) == 1:
            return vivos[0], ultimo_bit
    return vivos[0], ultimo_bit


def senal_can(tramas: list[TramaCAN], bitrate: float, fs: float, *,
              ack: bool = True, crc_malo=(), relleno_malo=(),
              jitter: float = 0.0, error_reloj: float = 0.0,
              semilla: int = 0, canal: str = "RX") -> Traza:
    """Traza RX de varias tramas seguidas.

    crc_malo:     índices de tramas con el CRC estropeado (un bit).
    relleno_malo: índices de tramas en las que el primer bit de
                  relleno sale igual que los cinco anteriores; los
                  receptores lo detectan y envían la bandera de
                  error (6 dominantes) y su delimitador (8 recesivos).
    error_reloj:  el emisor va a bitrate·(1 + error_reloj).
    """
    tb = 1.0 / (bitrate * (1.0 + error_reloj))
    cr = Cronograma({canal: 1})
    cr.espera(11 * tb)                        # bus en reposo
    for k, t in enumerate(tramas):
        bits = bits_trama(t, ack=ack, crc_malo=k in crc_malo)
        if k in relleno_malo:
            base = bits_sin_relleno(t)
            relleno, pos = rellenar(base + _num(crc15(base), 15))
            p = pos[0]
            bits = relleno[:p] + [relleno[p - 1]] \
                + [0] * 6 + [1] * 8
        for b in bits:
            cr.pon(canal, b)
            cr.espera(tb)
        cr.pon(canal, 1)
        cr.espera(3 * tb)                      # espacio entre tramas
    cr.espera(8 * tb)
    return cr.traza(fs, jitter=jitter, semilla=semilla)


class DecodificadorCAN(Decodificador):
    """CAN 2.0A y 2.0B a una velocidad fija."""

    nombre = "can"

    def __init__(self, bitrate: float, *, punto_muestreo: float = 0.875,
                 canal: str = "RX") -> None:
        self.bitrate = bitrate
        self.pm = punto_muestreo
        self.canal = canal
        self.canales = (canal,)

    def decodificar(self, traza: Traza) -> list[Evento]:
        self.comprobar_canales(traza)
        s = traza.canales[self.canal]
        tb = traza.fs / self.bitrate              # muestras por bit
        ev: list[Evento] = []
        i = 0
        recesivos = 11            # el inicio cuenta como reposo
        while i < len(s) - 1:
            # SOF: flanco a dominante tras 11 recesivos (bus libre)
            if s[i] == 1 and s[i + 1] == 0 and recesivos >= 10.5:
                i = self._trama(s, i + 1, tb, traza, ev)
                # tras una trama completa basta el espacio entre
                # tramas; tras un error hay que ver 11 recesivos
                recesivos = 11 if ev and ev[-1].tipo == "eof" else 0
                continue
            if s[i] == 1:
                recesivos += 1.0 / tb
            else:
                recesivos = 0
            i += 1
        return ev

    def _trama(self, s, i0, tb, traza, ev) -> int:
        """Lee una trama desde el SOF en la muestra i0. Devuelve la
        muestra desde la que seguir buscando."""
        inicio = [float(i0)]           # inicio del bit actual
        n = len(s)

        def leer() -> int | None:
            """Siguiente bit en el punto de muestreo, con
            resincronización en los flancos recesivo -> dominante."""
            j = int(inicio[0] + self.pm * tb)
            if j >= n:
                return None
            b = s[j]
            fin = inicio[0] + tb
            # busca un flanco 1 -> 0 cerca del final del bit
            siguiente = fin
            for k in range(int(inicio[0] + 0.6 * tb),
                           min(n - 1, int(fin + 0.4 * tb))):
                if s[k] == 1 and s[k + 1] == 0:
                    siguiente = k + 1
                    break
            inicio[0] = siguiente
            return b

        crudos: list[int] = []          # sin relleno
        racha, ultimo = 0, None
        t_sof = traza.t(i0)

        def bit_util() -> int | None:
            nonlocal racha, ultimo
            b = leer()
            if b is None:
                return None
            if racha == 5:                     # toca bit de relleno
                if b == ultimo:
                    raise _ErrorRelleno(traza.t(int(inicio[0] - tb)))
                racha, ultimo = 1, b
                b = leer()
                if b is None:
                    return None
            racha = racha + 1 if b == ultimo else 1
            ultimo = b
            crudos.append(b)
            return b

        def campo(nbits: int) -> int | None:
            v = 0
            for _ in range(nbits):
                b = bit_util()
                if b is None:
                    return None
                v = (v << 1) | b
            return v

        try:
            if bit_util() != 0:
                return int(inicio[0])
            ev.append(Evento(t_sof, t_sof + 1 / self.bitrate, "sof"))
            ida = campo(11)
            srr = bit_util()
            ide = bit_util()
            if ida is None or ide is None:
                raise _Corte()
            if ide:
                idb = campo(18)
                rtr = bit_util()
                campo(2)                       # r1, r0
                ident, ext = (ida << 18) | idb, True
            else:
                rtr = srr
                bit_util()                     # r0
                ident, ext = ida, False
            t_id = traza.t(int(inicio[0]))
            ev.append(Evento(t_sof, t_id, "id", ident, extra={
                "extendida": ext, "rtr": bool(rtr)}))
            dlc = campo(4)
            if dlc is None:
                raise _Corte()
            ev.append(Evento(traza.t(int(inicio[0])),
                             traza.t(int(inicio[0])), "dlc", dlc))
            datos = []
            for _ in range(0 if rtr else min(dlc, 8)):
                t0 = traza.t(int(inicio[0]))
                v = campo(8)
                if v is None:
                    raise _Corte()
                datos.append(v)
                t1 = traza.t(int(inicio[0]))
                ev.append(Evento(t0, t1, "dato", v))
            calculado = crc15(crudos)
            t0 = traza.t(int(inicio[0]))
            crc = campo(15)
            if crc is None:
                raise _Corte()
            if racha == 5:                     # relleno tras el CRC
                b = leer()
                if b == ultimo:
                    raise _ErrorRelleno(traza.t(int(inicio[0] - tb)))
            e = Evento(t0, traza.t(int(inicio[0])), "crc", crc)
            if crc != calculado:
                e.error = (f"CRC mal: llega 0x{crc:04X}, se calcula "
                           f"0x{calculado:04X}")
            ev.append(e)
            # tras el CRC ya no hay relleno
            delim = leer()
            t0 = traza.t(int(inicio[0]))
            ack = leer()
            delim2 = leer()
            if None in (delim, ack, delim2):
                raise _Corte()
            if delim == 0:
                ev.append(Evento(t0, t0, "forma",
                                 error="delimitador del CRC dominante"))
            ev.append(Evento(t0, t0 + 1 / self.bitrate, "ack",
                             error=None if ack == 0 else
                             "sin ACK: nadie ha recibido la trama"))
            eof = [leer() for _ in range(7)]
            t1 = traza.t(int(inicio[0]))
            if None in eof:
                raise _Corte()
            if 0 in eof or delim2 == 0:
                ev.append(Evento(t0, t1, "eof", error="error de forma "
                                 "en el EOF (¿bandera de error?)"))
            else:
                ev.append(Evento(t0, t1, "eof", extra={
                    "id": ident, "datos": bytes(datos)}))
            return int(inicio[0])
        except _ErrorRelleno as err:
            ev.append(Evento(err.t, err.t, "relleno", error="error "
                             "de relleno: seis bits iguales"))
            j = int(inicio[0])
            k = j
            while k < n and s[k] == 1:
                k += 1
            ceros = 0
            while k < n and s[k] == 0:
                ceros += 1
                k += 1
            if ceros >= 5 * tb:
                ev.append(Evento(traza.t(k - ceros), traza.t(k),
                                 "bandera-error",
                                 extra={"bits": round(ceros / tb)}))
            return k
        except _Corte:
            ev.append(Evento(t_sof, traza.duracion, "trama",
                             error="trama cortada al final"))
            return n


class _ErrorRelleno(Exception):
    def __init__(self, t: float) -> None:
        super().__init__()
        self.t = t


class _Corte(Exception):
    pass


def tramas_de(eventos: list[Evento]) -> list[tuple[int, bytes]]:
    """(identificador, datos) de las tramas completas y correctas."""
    out = []
    ok = True
    for e in eventos:
        if e.tipo == "sof":
            ok = True
        if e.error:
            ok = False
        if e.tipo == "eof" and ok and "id" in e.extra:
            out.append((e.extra["id"], e.extra["datos"]))
    return out
