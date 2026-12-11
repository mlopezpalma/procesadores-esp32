"""Pruebas del panel domótico del capítulo 79 (proyecto 79a): estados y mensajes MQTT.

La lógica es panel_logica.c, el mismo archivo que compila el ESP32, compilado aquí con gcc (-Werror) y llamado con
ctypes (panel79/logica.py).

1. Las órdenes: temas y cargas de Zigbee2MQTT y del nodo de relés, brillo recortado y búfer que no cabe.
2. La confirmación: el interruptor solo cambia cuando el aparato contesta, con JSON escrito de varias formas.
3. El vencimiento: sin respuesta en 3 s, «sin respuesta», también cuando millis() da la vuelta.
4. La disponibilidad de Z2M 1.x y 2.x y la última voluntad del nodo de relés.
5. Los sensores y la curva del día: medias de 5 min, huecos, vuelta del día y sin hora.
6. Las suscripciones, sin repetidos.
7. De punta a punta contra Mosquitto: el «panel» (la lógica C) y una casa simulada (Z2M + 79b) por MQTT.
"""
from __future__ import annotations

import queue
import sys
import time
from pathlib import Path

import pytest

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI.parent))

from mqtt import broker_local  # noqa: E402
from panel79.logica import SIN_HORA, Panel, compilar  # noqa: E402

LAMPARA, COCINA, MESILLA, RIEGO, VENTILADOR = range(5)


@pytest.fixture(scope="module")
def so(tmp_path_factory):
    try:
        return compilar(tmp_path_factory.mktemp("panel79"))
    except FileNotFoundError:
        pytest.skip("sin gcc")


@pytest.fixture
def p(so):
    return Panel(so)


def test_ordenes_z2m_y_reles(p):
    assert p.orden(LAMPARA, True, 128) == ("zigbee2mqtt/salon/lampara/set",
                                           '{"state":"ON","brightness":128}')
    assert p.orden(LAMPARA, True, 300)[1] == '{"state":"ON","brightness":254}'   # Z2M: 0–254
    assert p.orden(LAMPARA, False, 128)[1] == '{"state":"OFF"}'                  # apagar no lleva brillo
    assert p.orden(COCINA, True, 128)[1] == '{"state":"ON"}'                     # no regulable
    assert p.orden(RIEGO, True) == ("casa/nodo-reles/r1/set", "ON")
    assert p.orden(VENTILADOR, False) == ("casa/nodo-reles/r2/set", "OFF")
    assert p.orden(7, True) is None                                              # no existe


def test_orden_que_no_cabe_no_deja_pendiente(p):
    assert p.orden(LAMPARA, True, 128, nt=10) is None
    assert p.orden(LAMPARA, True, 128, nc=12) is None
    assert not p.aparato(LAMPARA)["pendiente"]


def test_solo_cambia_cuando_el_aparato_confirma(p):
    assert p.aparato(LAMPARA)["estado"] == "desconocido"
    p.orden(LAMPARA, True, 200, t_ms=0)
    a = p.aparato(LAMPARA)
    assert a["pendiente"] and a["estado"] == "desconocido"
    c = p.mensaje("zigbee2mqtt/salon/lampara", '{ "state" : "ON", "brightness": 200, "linkquality": 90 }')
    assert c & 1
    a = p.aparato(LAMPARA)
    assert a == {"estado": "encendido", "brillo": 200, "pendiente": False, "fallo": False, "disponible": True}
    p.mensaje("casa/nodo-reles/r1/estado", "ON")
    assert p.aparato(RIEGO)["estado"] == "encendido"
    p.mensaje("casa/nodo-reles/r1/estado", "OFF")
    assert p.aparato(RIEGO)["estado"] == "apagado"


def test_mensajes_ajenos_no_cambian_nada(p):
    assert p.mensaje("zigbee2mqtt/salon/lampara/set", '{"state":"ON"}') == 0      # la propia orden
    assert p.mensaje("zigbee2mqtt/salon/lampara", '{"linkquality": 40}') == 0     # sin «state»
    assert p.mensaje("zigbee2mqtt/salon/lamparas", '{"state":"ON"}') == 0
    assert p.aparato(LAMPARA)["estado"] == "desconocido"


@pytest.mark.parametrize("t0", [1000, 0xFFFFF000])   # también si millis() da la vuelta
def test_orden_sin_respuesta_vence_a_los_3_s(p, t0):
    p.orden(MESILLA, True, 60, t_ms=t0)
    assert p.tick((t0 + 2999) & 0xFFFFFFFF) == 0
    assert p.aparato(MESILLA)["pendiente"]
    assert p.tick((t0 + 3000) & 0xFFFFFFFF) == 1 << MESILLA
    a = p.aparato(MESILLA)
    assert a["fallo"] and not a["pendiente"] and a["estado"] == "desconocido"
    p.mensaje("zigbee2mqtt/dormitorio/mesilla", '{"state":"OFF"}')               # contesta tarde
    assert not p.aparato(MESILLA)["fallo"]


def test_disponibilidad(p):
    p.mensaje("zigbee2mqtt/cocina/techo/availability", '{"state":"offline"}')    # Z2M 2.x
    assert not p.aparato(COCINA)["disponible"]
    p.mensaje("zigbee2mqtt/cocina/techo/availability", "online")                 # Z2M 1.x
    assert p.aparato(COCINA)["disponible"]
    c = p.mensaje("casa/nodo-reles/disponible", "offline")                       # última voluntad de 79b
    assert c == (1 << RIEGO) | (1 << VENTILADOR)
    assert not p.aparato(RIEGO)["disponible"] and not p.aparato(VENTILADOR)["disponible"]


def test_sensores_json_y_texto(p):
    c = p.mensaje("zigbee2mqtt/salon/sensor", '{"temperature": 21.4, "humidity": 48, "linkquality": 90}')
    assert c == (1 << 16) | (1 << 17)
    assert p.sensor(0) == (pytest.approx(21.4), True) and p.sensor(1)[0] == pytest.approx(48)
    p.mensaje("casa/energia/potencia", "742")
    assert p.sensor(3) == (742.0, True)
    assert p.mensaje("casa/exterior/temperatura", "sin dato") == 0               # se ignora
    assert p.sensor(2) == (0.0, False)


def test_curva_del_dia(p):
    t = "casa/exterior/temperatura"
    for s, v in ((0, "10.0"), (60, "11.0"), (299, "12.0"), (300, "20.0"), (1200, "5.5")):
        p.mensaje(t, v, s)
    d = p.dia(2)
    assert d[0] == 110            # media de 10, 11 y 12 °C en décimas
    assert d[1] == 200 and d[2] is None and d[3] is None and d[4] == 55
    p.mensaje(t, "-3.2", 86399)   # 23:59:55, último paso
    assert p.dia(2)[287] == -32 and p.dia(2)[5] is None
    p.mensaje(t, "8.0", 30)       # día siguiente: el paso 0 vuelve a empezar
    d = p.dia(2)
    assert d[0] == 80 and d[287] == -32 and d[4] == 55   # lo demás es de hace menos de un día
    antes = p.dia(2)
    p.mensaje(t, "30.0", SIN_HORA)                        # sin NTP: no se guarda
    assert p.dia(2) == antes and p.sensor(2)[0] == pytest.approx(30.0)
    assert all(v is None for v in p.dia(3))               # el consumo no lleva curva


def test_suscripciones_sin_repetidos(p):
    s = p.suscripciones()
    assert len(s) == len(set(s)) == 12
    assert "zigbee2mqtt/salon/sensor" in s and "casa/nodo-reles/disponible" in s
    assert "zigbee2mqtt/dormitorio/mesilla/availability" in s
    assert not any(t.endswith("/set") for t in s)


@pytest.mark.skipif(not broker_local.disponible(), reason="sin Mosquitto")
def test_de_punta_a_punta_con_mosquitto(so):
    import paho.mqtt.client as mqtt
    from panel79.casa_simulada import CasaSimulada

    p = Panel(so)
    llegados: queue.Queue = queue.Queue()
    with broker_local.BrokerLocal() as b, CasaSimulada("127.0.0.1", b.puerto, mudos=("dormitorio/mesilla",)) as casa:
        cli = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id="panel-prueba")
        cli.on_message = lambda c, u, m: llegados.put((m.topic, m.payload))
        cli.connect("127.0.0.1", b.puerto)
        cli.loop_start()
        cli.subscribe([(t, 1) for t in p.suscripciones()])
        t0 = time.monotonic()

        def ms() -> int:
            return int((time.monotonic() - t0) * 1000)

        def vaciar(hasta, segundos=3.0):
            fin = time.monotonic() + segundos
            while time.monotonic() < fin:
                try:
                    tema, carga = llegados.get(timeout=0.05)
                    p.mensaje(tema, carga)
                except queue.Empty:
                    pass
                p.tick(ms())
                if hasta():
                    return True
            return False

        # Los retenidos dejan el estado inicial de todos los aparatos
        assert vaciar(lambda: all(p.aparato(i)["estado"] == "apagado" for i in range(5)))
        for i, brillo in ((LAMPARA, 150), (RIEGO, -1), (MESILLA, 90)):
            tema, carga = p.orden(i, True, brillo, ms())
            cli.publish(tema, carga, qos=1)
        assert vaciar(lambda: p.aparato(LAMPARA)["estado"] == p.aparato(RIEGO)["estado"] == "encendido")
        assert p.aparato(LAMPARA)["brillo"] == 150
        assert vaciar(lambda: p.aparato(MESILLA)["fallo"], segundos=5)      # el mudo vence
        assert p.aparato(MESILLA)["estado"] == "apagado"
        casa.medir(22.3, 51, 9.5, 640)
        assert vaciar(lambda: p.sensor(3)[1])
        assert p.sensor(0)[0] == pytest.approx(22.3) and p.sensor(2)[0] == pytest.approx(9.5)
        assert ("zigbee2mqtt/salon/lampara/set", '{"state":"ON","brightness":150}') in casa.ordenes
        cli.loop_stop()
        cli.disconnect()
