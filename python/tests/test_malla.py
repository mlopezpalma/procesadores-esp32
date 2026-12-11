"""Pruebas del paquete malla (capítulo 52): Meshtastic por dentro.

- AES con los vectores de FIPS-197 (apéndice C) y el modo CTR con los de
  NIST SP 800-38A (F.5.1).
- Cabecera de 16 bytes, hash del canal y nonce según el firmware 2.7.26.
- Protobuf con paquetes de ejemplo: bytes escritos a mano según la codificación
  de protobuf (clave = número de campo << 3 | tipo) y, si está instalado el
  paquete oficial meshtastic==2.7.11, comparación con sus clases.
- Diccionarios que entrega meshtastic==2.7.11 al recibir (capturados con la
  biblioteca real y copiados aquí) para el cliente de PC.
- Inundación, presets y la pasarela MQTT con un Mosquitto local.
"""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path

import pytest

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI.parent))

from lora import aire  # noqa: E402
from malla import aes, inundacion, presets  # noqa: E402
from malla import protocolo as P  # noqa: E402
from malla.cliente import describir  # noqa: E402
from malla.pasarela_mqtt import Pasarela, leer_canal  # noqa: E402
from mqtt import broker_local  # noqa: E402


# --- AES ----------------------------------------------------------------------
def test_aes128_fips197_c1():
    k = aes.expandir_clave(bytes(range(16)))
    assert aes.cifrar_bloque(k, bytes.fromhex("00112233445566778899aabbccddeeff")).hex() == \
        "69c4e0d86a7b0430d8cdb78070b4c55a"


def test_aes256_fips197_c3():
    k = aes.expandir_clave(bytes(range(32)))
    assert aes.cifrar_bloque(k, bytes.fromhex("00112233445566778899aabbccddeeff")).hex() == \
        "8ea2b7ca516745bfeafc49904b496089"


def test_ctr_sp800_38a_f51():
    clave = bytes.fromhex("2b7e151628aed2a6abf7158809cf4f3c")
    ctr0 = bytes.fromhex("f0f1f2f3f4f5f6f7f8f9fafbfcfdfeff")
    claro = bytes.fromhex("6bc1bee22e409f96e93d7e117393172aae2d8a571e03ac9c9eb76fac45af8e51"
                          "30c81c46a35ce411e5fbc1191a0a52eff69f2445df4f9b17ad2b417be66c3710")
    cifrado = ("874d6191b620e3261bef6864990db6ce9806f66b7970fdff8617187bb9fffdff"
               "5ae4df3edbd5d35e5b4f09020db03eab1e031dda2fbe03d1792170a0f3009cee")
    assert aes.ctr(clave, ctr0, claro).hex() == cifrado
    assert aes.ctr(clave, ctr0, bytes.fromhex(cifrado)) == claro       # simétrico


# --- cabecera, canal y nonce ---------------------------------------------------
def test_cabecera_ida_y_vuelta_y_banderas():
    c = P.Cabecera(P.DIFUSION, 0xA1B2C3D4, 0x01020304, saltos=2, quiere_ack=True, via_mqtt=False,
                   saltos_inicio=3, canal=8, siguiente=0, retransmisor=0x7F)
    b = c.a_bytes()
    assert len(b) == 16
    assert b[:4] == b"\xff\xff\xff\xff" and b[4:8] == bytes.fromhex("d4c3b2a1")   # little endian
    assert b[12] == 0b011_0_1_010                 # hop_start 3 | MQTT 0 | ACK 1 | hop_limit 2
    assert P.Cabecera.de_bytes(b) == c
    assert c.saltos_hechos == 1
    with pytest.raises(ValueError):
        P.Cabecera(1, 2, 3, 8, False, False, 3, 0).a_bytes()


def test_clave_por_defecto_y_hash_del_canal():
    assert P.expandir_psk(b"\x01") == P.DEFAULT_PSK
    assert P.expandir_psk(b"\x02")[-1] == P.DEFAULT_PSK[-1] + 1
    assert P.expandir_psk(b"") == b"" and P.expandir_psk(b"\x00") == b""
    assert len(P.expandir_psk(b"abc")) == 16
    assert P.hash_canal("LongFast", b"\x01") == 8          # el «canal 8» de las capturas


def test_nonce_y_cifrado_reversible():
    n = P.nonce(0xA1B2C3D4, 0x01020304)
    assert n == bytes.fromhex("0403020100000000" "d4c3b2a1" "00000000")
    datos = P.Data(portnum=1, payload=b"hola malla").SerializeToString()
    c = P.cifrar(P.DEFAULT_PSK, 0xA1B2C3D4, 0x01020304, datos)
    assert c != datos and len(c) == len(datos)              # CTR no rellena
    assert P.descifrar(P.DEFAULT_PSK, 0xA1B2C3D4, 0x01020304, c) == datos


# --- protobuf con paquetes de ejemplo ------------------------------------------
def test_data_byte_a_byte():
    # campo 1 varint (0x08) = 1 · campo 2 bytes (0x12) de 4 bytes = «hola»
    assert P.Data(portnum=1, payload=b"hola").SerializeToString() == bytes.fromhex("08011204") + b"hola"
    d = P.Data.FromString(bytes.fromhex("0843") + bytes.fromhex("1205") + bytes.fromhex("1a03") + b"abc")
    assert d.portnum == 67 and d.payload == bytes.fromhex("1a03") + b"abc"


def test_meshpacket_byte_a_byte():
    m = P.MeshPacket()
    setattr(m, "from", 0x1234)
    m.to = P.DIFUSION
    m.decoded.CopyFrom(P.Data(portnum=1, payload=b"hola"))
    # from: fixed32 (0x0d) · to: fixed32 (0x15) · decoded: mensaje (0x22) de 8 bytes
    assert m.SerializeToString() == bytes.fromhex("0d34120000" "15ffffffff" "2208") + \
        bytes.fromhex("08011204") + b"hola"


def _sobre_telemetria(clave_cifrado=P.DEFAULT_PSK):
    t = P.Telemetry(time=1_700_000_000)
    t.environment_metrics.temperature = 21.5
    t.environment_metrics.relative_humidity = 40.0
    d = P.Data(portnum=67, payload=t.SerializeToString())
    p = P.MeshPacket(to=P.DIFUSION, id=0x1234567, hop_limit=2, hop_start=3, rx_snr=-7.5, rx_rssi=-110)
    setattr(p, "from", 0xA1B2C3D4)
    p.encrypted = P.cifrar(clave_cifrado, 0xA1B2C3D4, 0x1234567, d.SerializeToString())
    return P.ServiceEnvelope(packet=p, channel_id="LongFast", gateway_id="!a1b2c3d4").SerializeToString()


def test_sobre_mqtt_cifrado_de_telemetria():
    r = P.leer_sobre_mqtt(_sobre_telemetria(), {"LongFast": P.DEFAULT_PSK})
    assert r["de"] == "!a1b2c3d4" and r["a"] == "!ffffffff"
    assert r["puerto"] == "TELEMETRY_APP" and r["temperatura_c"] == 21.5 and r["humedad_pct"] == 40.0
    assert r["saltos_inicio"] - r["saltos"] == 1
    sin_clave = P.leer_sobre_mqtt(_sobre_telemetria(), {})
    assert sin_clave.get("cifrado") and "puerto" not in sin_clave


def test_paquete_de_radio_completo_y_clave_equivocada():
    cab = P.Cabecera(P.DIFUSION, 0x11223344, 77, 3, False, False, 3, P.hash_canal("LongFast", b"\x01"))
    pos = P.Position(latitude_i=413_870_000, longitude_i=21_700_000, altitude=12, sats_in_view=7)
    aire_ = P.construir_aire(cab, P.Data(portnum=3, payload=pos.SerializeToString()), P.DEFAULT_PSK)
    c, d = P.leer_aire(aire_, {8: P.DEFAULT_PSK})
    assert c.origen == 0x11223344 and P.carga_legible(d) == {
        "puerto": "POSITION_APP", "lat": pytest.approx(41.387), "lon": pytest.approx(2.17), "alt_m": 12, "sats": 7}
    _, nada = P.leer_aire(aire_, {9: P.DEFAULT_PSK})          # otro canal: no se intenta
    assert nada is None


def test_compatible_con_el_paquete_oficial():
    oficial = pytest.importorskip("meshtastic.protobuf.mqtt_pb2")
    mesh_pb2 = pytest.importorskip("meshtastic.protobuf.mesh_pb2")
    s = oficial.ServiceEnvelope.FromString(_sobre_telemetria())
    assert s.channel_id == "LongFast" and getattr(s.packet, "from") == 0xA1B2C3D4
    txt = mesh_pb2.Data(portnum=1, payload=b"hola").SerializeToString()
    assert P.carga_legible(P.Data.FromString(txt))["texto"] == "hola"


# --- cliente de PC: diccionarios reales de meshtastic==2.7.11 -------------------
RECIBIDO_TEXTO = {"from": 2712847316, "to": 4294967295, "decoded": {"portnum": "TEXT_MESSAGE_APP",
                  "payload": b"hola", "bitfield": 0, "text": "hola"}, "id": 5, "rxSnr": -6.25,
                  "hopLimit": 1, "rxRssi": -112, "hopStart": 3, "fromId": "!a1b2c3d4", "toId": "^all"}
RECIBIDO_POSICION = {"from": 2712847316, "to": 4294967295, "decoded": {"portnum": "POSITION_APP",
                     "position": {"latitudeI": 413870000, "longitudeI": 21700000,
                                  "latitude": 41.387, "longitude": 2.17}},
                     "id": 6, "rxSnr": -6.25, "hopLimit": 1, "rxRssi": -112, "hopStart": 3, "fromId": "!a1b2c3d4"}


def test_cliente_describe_lo_que_entrega_la_biblioteca():
    assert describir(RECIBIDO_TEXTO) == "!a1b2c3d4: «hola» · 2 saltos · SNR -6.2 dB, RSSI -112 dBm"
    assert describir(RECIBIDO_POSICION).startswith("!a1b2c3d4: posición 41.387, 2.17")


# --- presets y región -----------------------------------------------------------
def test_presets_de_meshradio_h():
    assert presets.PRESETS["LongFast"] == (250, 11, 5)
    assert presets.PRESETS["LongSlow"] == (125, 12, 8)
    assert presets.frecuencia_canal(presets.EU_868, "LongFast") == pytest.approx(869.525)
    assert presets.canales(presets.EU_868, "LongFast") == 1
    assert presets.canales(presets.EU_868, "ShortTurbo") == 0          # 500 kHz no cabe
    # el preámbulo de 16 símbolos alarga 8 símbolos respecto al de 8
    t16 = presets.tiempo_en_aire("LongFast", 40)
    t8 = aire.tiempo_en_aire_sx126x(56, 11, 250e3, 5, preambulo=8)
    assert t16 - t8 == pytest.approx(8 * aire.duracion_simbolo(11, 250e3))


def test_ranura_de_contienda():
    # 2,25 símbolos de CAD + 7,6 ms; LongFast: símbolo de 8,192 ms
    assert presets.ranura_ms("LongFast") == pytest.approx(2.25 * 8.192 + 7.6)


# --- inundación -----------------------------------------------------------------
def _linea(n, roles=None):
    roles = roles or {}
    return [inundacion.Nodo(f"N{i}", float(i), 0.0, roles.get(i, "CLIENT")) for i in range(n)]


def test_hop_limit_3_llega_a_4_enlaces():
    r = inundacion.simular(_linea(7), "N0", alcance=1.2, saltos=3)
    assert r.salto == {"N0": 0, "N1": 1, "N2": 2, "N3": 3, "N4": 4}
    assert [h for _, _, h in r.emisiones] == [3, 2, 1, 0]


def test_cliente_mudo_corta_la_cadena():
    r = inundacion.simular(_linea(5, {2: "CLIENT_MUTE"}), "N0", alcance=1.2, saltos=3)
    assert "N3" not in r.salto


def test_cancelacion_y_routers():
    # Dos vecinos a la misma distancia del origen y entre sí: el primero que
    # retransmite hace callar al otro si es CLIENT, pero no si es ROUTER.
    nodos = [inundacion.Nodo("O", 0, 0), inundacion.Nodo("A", 1, 0), inundacion.Nodo("B", 0.9, 0.3)]
    r = inundacion.simular(nodos, "O", alcance=1.2, saltos=3)
    assert len(r.canceladas) == 1 and r.transmisiones == 2
    nodos = [inundacion.Nodo("O", 0, 0), inundacion.Nodo("A", 1, 0, "ROUTER"),
             inundacion.Nodo("B", 0.9, 0.3, "ROUTER")]
    r = inundacion.simular(nodos, "O", alcance=1.2, saltos=3)
    assert r.canceladas == [] and r.transmisiones == 3


def test_ventana_crece_con_la_snr():
    assert inundacion.ventana(-30) == 3 and inundacion.ventana(10) == 8
    assert inundacion.espera(-20, "CLIENT", 1.0, 0.99) < inundacion.espera(10, "CLIENT", 1.0, 0.99)
    assert inundacion.espera(10, "ROUTER", 1.0, 0.99) < inundacion.espera(-20, "CLIENT", 1.0, 0.0)


# --- pasarela MQTT ----------------------------------------------------------------
def test_pasarela_anuncia_una_vez_a_home_assistant():
    pas = Pasarela(dict([leer_canal("LongFast:AQ==")]))
    s1 = pas.procesar("msh/2/e/LongFast/!a1b2c3d4", _sobre_telemetria())
    s2 = pas.procesar("msh/2/e/LongFast/!a1b2c3d4", _sobre_telemetria())
    assert [t for t, _, _ in s1] == ["homeassistant/device/malla_a1b2c3d4/config",
                                     "malla/!a1b2c3d4/TELEMETRY_APP"]
    assert s1[0][2] is True and len(s2) == 1
    cfg = json.loads(s1[0][1])
    assert cfg["components"]["temp"]["device_class"] == "temperature"
    assert json.loads(s1[1][1])["temperatura_c"] == 21.5
    assert pas.procesar("msh/2/e/LongFast/!x", b"no es protobuf \xff\xff") == []


@pytest.mark.skipif(not broker_local.disponible(), reason="sin Mosquitto")
def test_pasarela_con_mosquitto():
    import paho.mqtt.client as mqtt

    pas = Pasarela({"LongFast": P.DEFAULT_PSK})
    vistos = {}
    with broker_local.BrokerLocal() as b:
        cli = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)

        def al_recibir(c, _u, msg):
            if msg.topic.startswith("msh/"):
                for tema, carga, ret in pas.procesar(msg.topic, msg.payload):
                    c.publish(tema, carga, retain=ret)
            else:
                vistos[msg.topic] = msg.payload

        cli.on_message = al_recibir
        cli.connect("127.0.0.1", b.puerto)
        cli.subscribe([("msh/2/e/#", 0), ("malla/#", 0), ("homeassistant/#", 0)])
        cli.loop_start()
        time.sleep(0.3)
        cli.publish("msh/2/e/LongFast/!a1b2c3d4", _sobre_telemetria())
        for _ in range(60):
            if "malla/!a1b2c3d4/TELEMETRY_APP" in vistos:
                break
            time.sleep(0.05)
        cli.loop_stop()
        cli.disconnect()
    assert json.loads(vistos["malla/!a1b2c3d4/TELEMETRY_APP"])["temperatura_c"] == 21.5
    assert "homeassistant/device/malla_a1b2c3d4/config" in vistos


# --- solución del ejercicio 14: aviso de helada limitado en el tiempo -------
def _telemetria(nodo: str, t: float) -> dict:
    return {"fromId": nodo, "rxSnr": 3.0, "hopStart": 3, "hopLimit": 3,
            "decoded": {"portnum": "TELEMETRY_APP",
                        "telemetry": {"environmentMetrics":
                                      {"temperature": t}}}}


def test_aviso_de_helada_limitado():
    from malla.aviso import Avisador
    a = Avisador(limite_c=2.0, intervalo_s=1800)
    assert a.decidir(_telemetria("!a", 5.0), 0) is None
    assert a.decidir(_telemetria("!a", 1.5), 10) == "Helada en !a: 1.5 °C"
    assert a.decidir(_telemetria("!a", 1.0), 600) is None      # muy pronto
    assert a.decidir(_telemetria("!b", 0.0), 600) is not None  # otro nodo
    assert a.decidir(_telemetria("!a", 1.0), 1811) is not None
    assert a.decidir(RECIBIDO_TEXTO, 5000) is None              # no es telemetría
