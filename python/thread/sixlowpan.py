"""Decodificador de cabeceras 6LoWPAN IPHC y NHC-UDP (capítulo 49).

Reconstruye la cabecera IPv6 de 40 B y la UDP de 8 B a partir de la
cabecera comprimida que viaja en una trama IEEE 802.15.4, como hace
la pila OpenThread al recibir. Fuentes:
- RFC 6282, §3.1.1 (LOWPAN_IPHC), §3.2.2 (IID desde la dirección
  MAC) y §4.3.3 (LOWPAN_NHC para UDP).
- RFC 4944, §6 (IID desde la dirección corta: 0000:00ff:fe00:XXXX).
- Las pruebas usan los vectores de tests/unit/test_lowpan.cpp de
  OpenThread, la pila que llevan el ESP32-C6 y el ESP32-H2.

Limitaciones: no trata cabeceras de extensión comprimidas (EID de
NHC 0 a 7, salvo UDP) ni la cabecera de malla (mesh header).
"""
from __future__ import annotations

import ipaddress
from dataclasses import dataclass, field

PREFIJO_LL = bytes.fromhex("fe80000000000000")  # fe80::/64


class Error6LoWPAN(ValueError):
    """Trama que no se puede descomprimir."""


@dataclass
class Resultado:
    """Cabeceras reconstruidas y desglose byte a byte."""
    clase_trafico: int = 0
    etiqueta_flujo: int = 0
    siguiente: int = 0
    saltos: int = 0
    origen: str = ""
    destino: str = ""
    udp: dict | None = None
    carga: bytes = b""
    bytes_cabecera: int = 0          # IPHC + NHC comprimidos
    desglose: list = field(default_factory=list)


def iid_desde_mac(mac: bytes) -> bytes:
    """IID de 64 bits a partir de la dirección 802.15.4.

    Extendida (8 B): se invierte el bit U/L (RFC 6282 §3.2.2).
    Corta (2 B): 0000:00ff:fe00:XXXX (RFC 4944 §6).
    """
    if len(mac) == 8:
        return bytes([mac[0] ^ 0x02]) + mac[1:]
    if len(mac) == 2:
        return bytes.fromhex("000000fffe00") + mac
    raise Error6LoWPAN("la dirección MAC debe tener 2 u 8 bytes")


class _Lector:
    """Lee los campos en línea uno tras otro y anota el desglose."""

    def __init__(self, datos: bytes, desglose: list):
        self.datos, self.pos, self.desglose = datos, 0, desglose

    def tomar(self, n: int, que: str) -> bytes:
        if self.pos + n > len(self.datos):
            raise Error6LoWPAN(f"trama truncada leyendo {que}")
        b = self.datos[self.pos:self.pos + n]
        if n:
            self.desglose.append((b.hex(" "), que))
        self.pos += n
        return b


def _direccion(lr: _Lector, ctx: bool, modo: int, mac: bytes,
               prefijo: bytes | None, que: str) -> bytes:
    """Dirección unicast según SAC/SAM o DAC/DAM (M = 0)."""
    if not ctx:
        if modo == 0:
            return lr.tomar(16, f"{que}: 128 bits en línea")
        if modo == 1:
            return PREFIJO_LL + lr.tomar(8, f"{que}: IID en línea")
        if modo == 2:
            corta = lr.tomar(2, f"{que}: 16 bits en línea")
            return PREFIJO_LL + iid_desde_mac(corta)
        return PREFIJO_LL + iid_desde_mac(mac)
    if prefijo is None:
        raise Error6LoWPAN(f"{que}: contexto sin prefijo conocido")
    if modo == 1:
        return prefijo + lr.tomar(8, f"{que}: IID en línea")
    if modo == 2:
        corta = lr.tomar(2, f"{que}: 16 bits en línea")
        return prefijo + iid_desde_mac(corta)
    return prefijo + iid_desde_mac(mac)


def _multicast(lr: _Lector, dac: bool, dam: int,
               prefijo: bytes | None) -> bytes:
    """Dirección multicast según DAC/DAM (M = 1)."""
    if not dac:
        if dam == 0:
            return lr.tomar(16, "destino: multicast en línea")
        if dam == 1:     # ffXX::00XX:XXXX:XXXX
            b = lr.tomar(6, "destino: multicast 48 bits")
            return b"\xff" + b[:1] + bytes(9) + b[1:]
        if dam == 2:     # ffXX::00XX:XXXX
            b = lr.tomar(4, "destino: multicast 32 bits")
            return b"\xff" + b[:1] + bytes(11) + b[1:]
        b = lr.tomar(1, "destino: multicast 8 bits")  # ff02::00XX
        return b"\xff\x02" + bytes(13) + b
    if dam != 0 or prefijo is None:
        raise Error6LoWPAN("M=1, DAC=1: modo reservado o sin contexto")
    # ffXX:XXLL:PPPP:PPPP:PPPP:PPPP:XXXX:XXXX (RFC 3306)
    b = lr.tomar(6, "destino: multicast con prefijo (48 bits)")
    return (b"\xff" + b[:2] + bytes([64]) + prefijo + b[2:])


def descomprimir(trama: bytes, mac_origen: bytes, mac_destino: bytes,
                 contextos: dict[int, bytes] | None = None
                 ) -> Resultado:
    """Descomprime una cabecera LOWPAN_IPHC (y NHC-UDP si la hay).

    trama: bytes desde el primero de IPHC hasta el final de la carga.
    mac_origen y mac_destino: direcciones 802.15.4 (2 u 8 bytes).
    contextos: {id: prefijo de 8 B}; en Thread el contexto 0 es el
    prefijo de malla local (mesh-local prefix).
    """
    contextos = contextos or {}
    r = Resultado()
    lr = _Lector(trama, r.desglose)
    b0, b1 = lr.tomar(2, "LOWPAN_IPHC (2 B de control)")
    if b0 >> 5 != 0b011:
        raise Error6LoWPAN(f"no es IPHC: despacho 0x{b0:02x}")
    tf, nh, hlim = (b0 >> 3) & 3, (b0 >> 2) & 1, b0 & 3
    cid, sac, sam = b1 >> 7, (b1 >> 6) & 1, (b1 >> 4) & 3
    m, dac, dam = (b1 >> 3) & 1, (b1 >> 2) & 1, b1 & 3
    ctx_o = ctx_d = 0
    if cid:
        c = lr.tomar(1, "CID: contextos de origen y destino")[0]
        ctx_o, ctx_d = c >> 4, c & 0x0F
    # Clase de tráfico (ECN 2 bits + DSCP 6 bits) y etiqueta de flujo
    if tf == 0:
        b = lr.tomar(4, "TF: ECN + DSCP + etiqueta de flujo")
        ecn, dscp = b[0] >> 6, b[0] & 0x3F
        r.etiqueta_flujo = int.from_bytes(b[1:], "big") & 0xFFFFF
    elif tf == 1:
        b = lr.tomar(3, "TF: ECN + etiqueta de flujo")
        ecn, dscp = b[0] >> 6, 0
        r.etiqueta_flujo = int.from_bytes(b, "big") & 0xFFFFF
    elif tf == 2:
        b = lr.tomar(1, "TF: ECN + DSCP")
        ecn, dscp = b[0] >> 6, b[0] & 0x3F
    else:
        ecn = dscp = 0
    r.clase_trafico = (dscp << 2) | ecn
    if not nh:
        r.siguiente = lr.tomar(1, "siguiente cabecera en línea")[0]
    r.saltos = (lr.tomar(1, "límite de saltos en línea")[0]
                if hlim == 0 else {1: 1, 2: 64, 3: 255}[hlim])
    # Direcciones
    if sac and sam == 0:
        org = bytes(16)                   # dirección sin especificar
    else:
        org = _direccion(lr, bool(sac), sam, mac_origen,
                         contextos.get(ctx_o), "origen")
    if m:
        dst = _multicast(lr, bool(dac), dam, contextos.get(ctx_d))
    else:
        if dac and dam == 0:
            raise Error6LoWPAN("M=0, DAC=1, DAM=00 es reservado")
        dst = _direccion(lr, bool(dac), dam, mac_destino,
                         contextos.get(ctx_d), "destino")
    r.origen = str(ipaddress.IPv6Address(org))
    r.destino = str(ipaddress.IPv6Address(dst))
    if nh:
        r.siguiente = 17
        r.udp = _udp(lr)
    r.bytes_cabecera = lr.pos
    r.carga = trama[lr.pos:]
    if r.udp is not None:
        r.udp["longitud"] = 8 + len(r.carga)
    return r


def _udp(lr: _Lector) -> dict:
    """LOWPAN_NHC para UDP: 11110CPP (RFC 6282 §4.3.3)."""
    nhc = lr.tomar(1, "LOWPAN_NHC UDP")[0]
    if nhc & 0xF8 != 0xF0:
        raise Error6LoWPAN(f"NHC 0x{nhc:02x} no soportado")
    c, p = (nhc >> 2) & 1, nhc & 3
    if p == 0:
        o = int.from_bytes(lr.tomar(2, "UDP: puerto origen"), "big")
        d = int.from_bytes(lr.tomar(2, "UDP: puerto destino"), "big")
    elif p == 1:
        o = int.from_bytes(lr.tomar(2, "UDP: puerto origen"), "big")
        d = 0xF000 | lr.tomar(1, "UDP: destino 0xf0XX")[0]
    elif p == 2:
        o = 0xF000 | lr.tomar(1, "UDP: origen 0xf0XX")[0]
        d = int.from_bytes(lr.tomar(2, "UDP: puerto destino"), "big")
    else:
        b = lr.tomar(1, "UDP: puertos 0xf0bX")[0]
        o, d = 0xF0B0 | (b >> 4), 0xF0B0 | (b & 0x0F)
    suma = None if c else int.from_bytes(
        lr.tomar(2, "UDP: suma de comprobación"), "big")
    return {"origen": o, "destino": d, "suma": suma}


def cabecera_ipv6(r: Resultado) -> bytes:
    """Los 40 B de la cabecera IPv6 reconstruida (RFC 8200 §3)."""
    lon = len(r.carga) + (8 if r.udp else 0)
    primera = (6 << 28) | (r.clase_trafico << 20) | r.etiqueta_flujo
    return (primera.to_bytes(4, "big") + lon.to_bytes(2, "big")
            + bytes([r.siguiente, r.saltos])
            + ipaddress.IPv6Address(r.origen).packed
            + ipaddress.IPv6Address(r.destino).packed)


def ahorro(r: Resultado) -> tuple[int, int]:
    """(bytes sin comprimir, bytes comprimidos) de IPv6 + UDP."""
    return 40 + (8 if r.udp else 0), r.bytes_cabecera
