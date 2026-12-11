"""Pruebas de la cola persistente (43) y de la trama ESP-NOW (44).

La cola de Python es gemela de la de proyectos/43b-cola-littlefs: se
comprueba el orden, el corte de luz a mitad de escritura, el
desbordamiento y que el formato coincide con el de la cabecera C++.
"""
from __future__ import annotations

import re
import struct
import sys
from pathlib import Path

import pytest

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI.parent))

from espnow import (ErrorTrama, MedidaSensor, construir_trama,  # noqa
                    leer_trama, tiempo_en_aire_us)
from mqtt.cola import ColaPersistente, crc8, registro  # noqa: E402

PROYECTOS = AQUI.parent.parent / "proyectos"


def test_crc8_smbus_valor_de_referencia():
    # Valor de comprobación del catálogo de CRC para CRC-8/SMBUS.
    assert crc8(b"123456789") == 0xF4


def test_orden_y_confirmacion(tmp_path):
    c = ColaPersistente(tmp_path)
    for i in range(5):
        c.meter("libro/s1/temperatura", f"{i}".encode())
    vistos = []
    while (r := c.siguiente()) is not None:
        vistos.append(r[2])
        c.confirmar(r[0])
    assert vistos == [b"0", b"1", b"2", b"3", b"4"]
    assert not (tmp_path / "cola.dat").exists()     # vacía: se borra


def test_sobrevive_a_un_reinicio_y_sigue_la_secuencia(tmp_path):
    c = ColaPersistente(tmp_path)
    for i in range(3):
        c.meter("t", bytes([i]))
    c.confirmar(c.siguiente()[0])           # llegó el PUBACK del 0
    c2 = ColaPersistente(tmp_path)          # reinicio de la placa
    assert [p[2] for p in c2.pendientes()] == [b"\x01", b"\x02"]
    assert c2.meter("t", b"\x03") == 3


def test_corte_de_luz_a_mitad_de_un_registro(tmp_path):
    c = ColaPersistente(tmp_path)
    c.meter("t", b"bueno")
    with open(tmp_path / "cola.dat", "ab") as f:
        f.write(registro(1, "t", b"a medias")[:-4])
    c2 = ColaPersistente(tmp_path)
    assert c2.truncados == 1
    assert [p[2] for p in c2.pendientes()] == [b"bueno"]
    assert c2.meter("t", b"otro") == 1      # reutiliza la secuencia


def test_confirmacion_fuera_de_orden_no_avanza(tmp_path):
    c = ColaPersistente(tmp_path)
    c.meter("t", b"a")
    c.meter("t", b"b")
    c.confirmar(1)
    assert c.siguiente()[2] == b"a"


def test_cola_llena_descarta_el_mas_antiguo(tmp_path):
    tam = len(registro(0, "t", bytes(20)))
    c = ColaPersistente(tmp_path, limite=10 * tam)
    for i in range(15):
        c.meter("t", bytes([i]) + bytes(19))
    pend = c.pendientes()
    assert len(pend) == 10 and c.descartados == 5
    assert pend[0][2][0] == 5 and pend[-1][2][0] == 14
    assert c.tamano() <= 10 * tam


def test_formato_igual_que_la_cabecera_cpp():
    h = (PROYECTOS / "43b-cola-littlefs" / "src" /
         "cola.h").read_text(encoding="utf-8")
    assert re.search(r"MAGIA\s*=\s*0xA5", h)
    assert "0x07" in h                        # mismo polinomio
    assert re.search(r"CABECERA\s*=\s*1 \+ 4 \+ 1 \+ 2", h)
    assert len(registro(7, "ab", b"xyz")) == 1 + 4 + 1 + 2 + 2 + 3 + 1


# --- ESP-NOW ----------------------------------------------------------

MAC_A = bytes.fromhex("246f28aabbcc")
MAC_B = bytes.fromhex("246f28ddeeff")


def test_trama_ida_y_vuelta():
    cuerpo = MedidaSensor(42, 21.37, 3712, 87).a_bytes()
    t = construir_trama(MAC_B, MAC_A, cuerpo, aleatorio=b"\x01" * 4)
    assert len(t) == 43 + len(cuerpo)
    d = leer_trama(t)
    assert d["destino"] == MAC_B and d["origen"] == MAC_A
    assert not d["difusion"] and d["version"] == 1
    m = MedidaSensor.de_bytes(d["cuerpo"])
    assert (m.secuencia, m.temp_c, m.bateria_mv, m.activo_ms) == \
        (42, 21.37, 3712, 87)


def test_trama_campos_de_la_guia_de_espressif():
    t = construir_trama(b"\xff" * 6, MAC_A, b"hola")
    assert t[:2] == b"\xd0\x00"                 # acción, sin DS
    assert t[16:22] == b"\xff" * 6              # dirección 3
    assert t[24] == 127                         # categoría fabricante
    assert t[25:28] == bytes.fromhex("18fe34")  # OUI de Espressif
    assert t[32] == 221 and t[33] == 5 + 4      # elemento y longitud
    assert t[37] == 4                           # tipo ESP-NOW
    assert leer_trama(t)["difusion"]


def test_trama_errores():
    t = bytearray(construir_trama(MAC_B, MAC_A, b"x"))
    t[40] ^= 0xFF
    with pytest.raises(ErrorTrama):
        leer_trama(bytes(t))                    # FCS mal
    with pytest.raises(ErrorTrama):
        construir_trama(MAC_B, MAC_A, bytes(251))
    with pytest.raises(ErrorTrama):
        MedidaSensor.de_bytes(bytes(11))


def test_tiempo_en_aire():
    # 192 µs de preámbulo + (43 + 250) bytes a 1 Mbit/s
    assert tiempo_en_aire_us(250) == 192 + 293 * 8
    assert tiempo_en_aire_us(0) == 192 + 43 * 8


def test_carga_igual_que_el_struct_del_sensor():
    src = (PROYECTOS / "44d-sensor-deep-sleep" / "include" /
           "medida.h").read_text(encoding="utf-8")
    assert "static_assert(sizeof(MedidaSensor) == 12" in src
    assert MedidaSensor.FORMATO.size == 12
    assert struct.calcsize("<BBIhHH") == 12
