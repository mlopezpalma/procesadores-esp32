"""Pruebas del paquete thread (capítulo 49), sin radio.

Los vectores de 6LoWPAN son los de tests/unit/test_lowpan.cpp de
OpenThread (github.com/openthread/openthread, rama main, consultado
el 2026-12-03): bytes IPHC que la propia pila genera y acepta, con
las direcciones MAC y la cabecera IPv6 esperadas. El contexto 0 de
esas pruebas es el prefijo de malla fd00:cafe:face:1234::/64.

El cliente CoAP se prueba contra un servidor aiocoap local que imita
al nodo 49d (mismas rutas y respuestas).
"""
from __future__ import annotations

import asyncio
import ipaddress
import socket
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from thread import coap, simulado  # noqa: E402
from thread.__main__ import main as cli  # noqa: E402
from thread.sixlowpan import (Error6LoWPAN, ahorro,  # noqa: E402
                              cabecera_ipv6, descomprimir,
                              iid_desde_mac)

h = bytes.fromhex
MAC_O = h("00005eef10221100")      # sTestMacSourceDefaultLong
MAC_D = h("00005eef10aabbcc")      # sTestMacDestinationDefaultLong
CORTA_O, CORTA_D = h("0000"), h("c003")
DIFUSION = h("ffff")
CTX = {0: h("fd00cafeface1234")}
CARGA = h("8000010203040506")      # sTestPayloadDefault

# (nombre de la prueba de OpenThread, IPHC, MAC origen, MAC destino,
#  origen IPv6, destino IPv6, saltos)
VECTORES = [
    ("TestFullyCompressableLongAddresses", "7a333a", MAC_O, MAC_D,
     "fe80::200:5eef:1022:1100", "fe80::200:5eef:10aa:bbcc", 64),
    ("TestFullyCompressableShortAddresses", "7a333a", CORTA_O,
     CORTA_D, "fe80::ff:fe00:0", "fe80::ff:fe00:c003", 64),
    ("TestSource16bitDestination16bitAddresses", "7a223a0001c004",
     CORTA_O, CORTA_D, "fe80::ff:fe00:1", "fe80::ff:fe00:c004", 64),
    ("TestSourceUnspecifiedAddress", "7a433a", MAC_O, CORTA_D,
     "::", "fe80::ff:fe00:c003", 64),
    ("TestMulticast8bitAddress", "7a3b3a02", MAC_O, DIFUSION,
     "fe80::200:5eef:1022:1100", "ff02::2", 64),
    ("TestMulticast48bitAddress", "7a393a050100300001", MAC_O,
     DIFUSION, "fe80::200:5eef:1022:1100", "ff05::1:30:1", 64),
    ("TestStatefulCompressableShortAddressesContext0", "7a773a",
     CORTA_O, CORTA_D, "fd00:cafe:face:1234::ff:fe00:0",
     "fd00:cafe:face:1234::ff:fe00:c003", 64),
    ("TestStatefulCompressableLongAddressesContext0", "7a773a",
     MAC_O, MAC_D, "fd00:cafe:face:1234:200:5eef:1022:1100",
     "fd00:cafe:face:1234:200:5eef:10aa:bbcc", 64),
    ("TestStatefulSource16bitDestination16bitContext0",
     "7a663afffcfffe", CORTA_O, CORTA_D,
     "fd00:cafe:face:1234::ff:fe00:fffc",
     "fd00:cafe:face:1234::ff:fe00:fffe", 64),
    ("TestStatefulSource64bitDestination64bitContext0",
     "7a553aabcdef0123456789c31da7020d41beef", CORTA_O, CORTA_D,
     "fd00:cafe:face:1234:abcd:ef01:2345:6789",
     "fd00:cafe:face:1234:c31d:a702:d41:beef", 64),
    ("TestStatefulMulticastDestination48bitContext0",
     "7a7c3a330000000001", MAC_O, CORTA_D,
     "fd00:cafe:face:1234:200:5eef:1022:1100",
     "ff33:40:fd00:cafe:face:1234:0:1", 64),
    ("TestHopLimit1", "79333a", CORTA_O, CORTA_D,
     "fe80::ff:fe00:0", "fe80::ff:fe00:c003", 1),
    ("TestHopLimit255", "7b333a", CORTA_O, CORTA_D,
     "fe80::ff:fe00:0", "fe80::ff:fe00:c003", 255),
    ("TestHopLimitInline", "78333a3f", CORTA_O, CORTA_D,
     "fe80::ff:fe00:0", "fe80::ff:fe00:c003", 63),
]


@pytest.mark.parametrize("nombre,iphc,mo,md,org,dst,saltos", VECTORES,
                         ids=[v[0] for v in VECTORES])
def test_vectores_openthread(nombre, iphc, mo, md, org, dst, saltos):
    r = descomprimir(h(iphc) + CARGA, mo, md, CTX)
    ip = ipaddress.IPv6Address
    assert ip(r.origen) == ip(org)
    assert ip(r.destino) == ip(dst)
    assert r.saltos == saltos
    assert r.siguiente == 0x3A          # ICMPv6 en línea
    assert r.carga == CARGA
    assert r.bytes_cabecera == len(h(iphc))


def test_clase_trafico_y_flujo():
    # TestTrafficClassFlowLabel3Bytes: versión|TC|flujo = 0x6011ac59
    r = descomprimir(h("6a3341ac593a") + CARGA, MAC_O, MAC_D)
    assert (r.clase_trafico, r.etiqueta_flujo) == (0x01, 0x1AC59)
    assert cabecera_ipv6(r)[:4] == h("6011ac59")
    # TestTrafficClassFlowLabel1Byte: 0x60d00000
    r = descomprimir(h("7233433a") + CARGA, MAC_O, MAC_D)
    assert cabecera_ipv6(r)[:4] == h("60d00000")
    # TestTrafficClassFlowLabelInline: 0x6ea12345
    r = descomprimir(h("6233ba0123453a") + CARGA, MAC_O, MAC_D)
    assert cabecera_ipv6(r)[:4] == h("6ea12345")


@pytest.mark.parametrize("iphc,org_p,dst_p,suma", [
    ("7e33f016331634beef", 5683, 5684, 0xBEEF),   # puertos en línea
    ("7e33f1163301beef", 5683, 61441, 0xBEEF),    # destino 0xf0XX
    ("7e33f2ff1633beef", 61695, 5683, 0xBEEF),    # origen 0xf0XX
    ("7e33f30fface", 61616, 61631, 0xFACE),       # ambos 0xf0bX
])
def test_udp_nhc(iphc, org_p, dst_p, suma):
    r = descomprimir(h(iphc) + CARGA, MAC_O, MAC_D)
    assert r.siguiente == 17
    assert r.udp == {"origen": org_p, "destino": dst_p, "suma": suma,
                     "longitud": 8 + len(CARGA)}
    sin, con = ahorro(r)
    assert (sin, con) == (48, len(h(iphc)))


def test_udp_multicast_comprimido():
    # TestUdpFullyCompressedMulticast: destino ff02::1
    r = descomprimir(h("7e3b01f30fface") + CARGA, MAC_O, MAC_D)
    assert r.destino == "ff02::1" and r.udp["destino"] == 61631


def test_cabecera_reconstruida_completa():
    r = descomprimir(h("7a333a") + CARGA, MAC_O, MAC_D)
    ip = cabecera_ipv6(r)
    assert len(ip) == 40
    assert ip[:8] == h("6000000000083a40")   # longitud 8, ICMPv6, 64
    assert ip[8:24] == h("fe800000000000000200") + h("5eef10221100")


def test_iid():
    assert iid_desde_mac(h("00005eef10221100")) == h("02005eef10221100")
    assert iid_desde_mac(h("0401")) == h("000000fffe000401")
    with pytest.raises(Error6LoWPAN):
        iid_desde_mac(h("0102030405"))


@pytest.mark.parametrize("iphc", [
    "40010203040506",   # TestErrorNoIphcDispatch
    "7a00",             # TestErrorTruncatedIphc
    "7a343a",           # TestErrorReservedValueDestination0100
    "7e3300",           # TestErrorUnknownNhc
])
def test_errores(iphc):
    with pytest.raises(Error6LoWPAN):
        descomprimir(h(iphc), MAC_O, MAC_D)


def test_contexto_desconocido():
    with pytest.raises(Error6LoWPAN):
        descomprimir(h("7a773a") + CARGA, MAC_O, MAC_D, {})


def test_cli_iphc(capsys):
    assert cli(["iphc", "7e33f30ffacedeadbeef", "--origen",
                "00005eef10221100", "--destino",
                "00005eef10aabbcc"]) == 0
    salida = capsys.readouterr().out
    assert "48 B sin comprimir, 6 B comprimidas" in salida


# ---------- CoAP contra un servidor local ----------

def _puerto_libre() -> int:
    with socket.socket(socket.AF_INET6, socket.SOCK_DGRAM) as s:
        s.bind(("::1", 0))
        return s.getsockname()[1]


def test_coap_contra_servidor_local():
    async def prueba():
        puerto = _puerto_libre()
        ctx, luz = await simulado.arrancar("::1", puerto)
        try:
            t = await coap.leer_temp("::1", puerto)
            assert t == pytest.approx(23.5)
            assert await coap.poner_luz("::1", True, puerto) == "1"
            assert luz.estado is True
            assert await coap.poner_luz("::1", False, puerto) == "0"
            assert luz.estado is False
            cliente = await aiocoap_cliente()
            cod, _ = await coap.pedir(
                cliente, coap.aiocoap.PUT,
                coap.uri("::1", "luz", puerto), b"7")
            await cliente.shutdown()
            assert cod == coap.aiocoap.BAD_REQUEST
            assert await coap.leer_rol("::1", puerto) == "router"
        finally:
            await ctx.shutdown()

    async def aiocoap_cliente():
        return await coap.aiocoap.Context.create_client_context()

    asyncio.run(prueba())


def test_uri():
    assert coap.uri("fd00::1", "temp") == "coap://[fd00::1]:5683/temp"
    assert coap.uri("nodo.local", "luz", 6000) == \
        "coap://nodo.local:6000/luz"
