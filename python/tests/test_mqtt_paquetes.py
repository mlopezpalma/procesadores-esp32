"""Pruebas del decodificador MQTT (capítulo 42), sin broker.

Los ejemplos de longitud restante son los de la tabla 2.4 de MQTT
3.1.1 (OASIS, 2014); los tipos y banderas, los de las tablas 2.1 y
2.2; las propiedades, las de la tabla 2-4 de MQTT 5.0.

Se ejecutan con:  python -m pytest -q tests
"""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from mqtt import paquetes as pq  # noqa: E402
from mqtt.paquetes import ErrorPaquete  # noqa: E402

TABLA_2_4 = [(0, "00"), (127, "7f"), (128, "8001"), (16383, "ff7f"),
             (16384, "808001"), (2097151, "ffff7f"),
             (2097152, "80808001"), (268435455, "ffffff7f")]


@pytest.mark.parametrize("valor,hexa", TABLA_2_4)
def test_longitud_tabla_de_la_especificacion(valor, hexa):
    assert pq.codificar_longitud(valor).hex() == hexa
    assert pq.decodificar_longitud(bytes.fromhex(hexa)) == \
        (valor, len(hexa) // 2)


def test_longitud_fuera_de_rango_y_de_cinco_bytes():
    with pytest.raises(ValueError):
        pq.codificar_longitud(268435456)
    with pytest.raises(ErrorPaquete):
        pq.decodificar_longitud(bytes.fromhex("ffffffff01"))
    with pytest.raises(ErrorPaquete):
        pq.decodificar_longitud(bytes.fromhex("80"))   # incompleta


def test_ejemplo_del_capitulo_publish_qos0():
    # PUBLISH QoS 0 de «22.5» en «a/b»: 30 09 0003 612f62 32322e35
    p = pq.publish("a/b", b"22.5")
    assert p.hex() == "300900" "03612f62" "32322e35"
    d = pq.decodificar(p)
    assert (d["tipo"], d["qos"], d["tema"], d["carga"]) == \
        ("PUBLISH", 0, "a/b", b"22.5")
    assert d["tamano"] == 11 and d["longitud"] == 9


def test_connect_311_con_will_usuario_y_clave():
    will = {"tema": "libro/s1/estado", "mensaje": b"offline",
            "qos": 1, "retain": True}
    b = pq.connect("s1", 15, True, "sensor1", b"clave", will)
    d = pq.decodificar(b)
    assert d["protocolo"] == "MQTT" and d["version"] == 4
    assert d["keep_alive"] == 15 and d["sesion_limpia"]
    assert d["will"]["tema"] == "libro/s1/estado"
    assert d["will"]["qos"] == 1 and d["will"]["retain"]
    assert d["usuario"] == "sensor1" and d["clave"] == b"clave"
    # bandera de conexión: usuario, clave, will retain, QoS 1, will,
    # sesión limpia = 1100 1110
    assert b[9] == 0b11101110


def test_connect_y_publish_mqtt5_con_propiedades():
    props = {"session_expiry_interval": 3600,
             "user_property": [("sala", "taller"), ("planta", "1")]}
    d = pq.decodificar(pq.connect("c5", version=5, propiedades=props))
    assert d["version"] == 5
    assert d["propiedades"]["session_expiry_interval"] == 3600
    assert d["propiedades"]["user_property"][1] == ("planta", "1")
    pp = {"message_expiry_interval": 60, "response_topic": "r/1",
          "correlation_data": b"\x01\x02", "content_type": "json"}
    d = pq.decodificar(pq.publish("t", b"{}", 1, ident=7, version=5,
                                  propiedades=pp), 5)
    assert d["id"] == 7 and d["propiedades"] == pp


def test_flujo_de_un_qos2_y_suscripcion():
    flujo = (pq.publish("t", b"x", 2, ident=9) + pq.ack("PUBREC", 9)
             + pq.ack("PUBREL", 9) + pq.ack("PUBCOMP", 9)
             + pq.subscribe(10, [("libro/+/estado", 1), ("#", 0)])
             + pq.pingreq())
    paquetes, resto = pq.trocear(flujo)
    assert resto == b""
    assert [p["tipo"] for p in paquetes] == [
        "PUBLISH", "PUBREC", "PUBREL", "PUBCOMP", "SUBSCRIBE",
        "PINGREQ"]
    assert paquetes[2]["id"] == 9
    assert paquetes[4]["filtros"][0] == {"filtro": "libro/+/estado",
                                         "qos": 1}
    assert pq.pingreq() == bytes([0xC0, 0x00])


def test_trocear_deja_el_paquete_a_medias_para_luego():
    b = pq.publish("tema/largo", bytes(300), 1, ident=1)
    paquetes, resto = pq.trocear(b[:150])
    assert paquetes == [] and resto == b[:150]
    paquetes, resto = pq.trocear(resto + b[150:])
    assert len(paquetes) == 1 and paquetes[0]["longitud"] == 314


@pytest.mark.parametrize("crudo,motivo", [
    ("3600", "QoS 3"),                          # PUBLISH QoS 3
    ("3804" "0001612b", "comodín"),             # tema «a+»… es «+»
    ("8205" "000a" "00", "banderas"),           # SUBSCRIBE banderas 0
    ("6002" "0001", "banderas"),                # PUBREL banderas 0
    ("c00100", "sobran"),                       # PINGREQ con un byte
    ("f000", "reservado"),                      # AUTH en 3.1.1
    ("300600", "faltan"),                       # cuerpo incompleto
])
def test_paquetes_mal_formados(crudo, motivo):
    if motivo == "comodín":
        crudo = pq.publish("a/+", b"").hex()
    with pytest.raises(ErrorPaquete):
        pq.decodificar(bytes.fromhex(crudo))


def test_publish_qos1_con_id_cero_y_dup_en_qos0():
    with pytest.raises(ErrorPaquete):
        pq.decodificar(pq.publish("t", b"", 1, ident=0))
    with pytest.raises(ErrorPaquete):
        pq.decodificar(pq.publish("t", b"", 0, dup=True))


def test_describir_es_legible():
    d = pq.decodificar(pq.publish("libro/s1/temperatura", b"21.5", 1,
                                  ident=3))
    assert pq.describir(d).startswith("PUBLISH qos=1 retain=0 id=3")
