"""Capítulo 74 — La parte de PC de la domótica Zigbee.

Las reglas se prueban como funciones puras, haciendo pasar el tiempo
a mano. La puesta en marcha (nombrar y enlazar), el motor de reglas
y el puente con la aplicación de escritorio se prueban contra un
Mosquitto local y una Zigbee2MQTT simulada con los tres aparatos.
También se comprueba la configuración de Zigbee2MQTT, el Compose y
el paquete de Home Assistant, y que los firmware anuncian los
modelos que espera casa.py.
"""
from __future__ import annotations

import re
import sys
import time
from datetime import datetime, timedelta
from pathlib import Path

import pytest
import yaml

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI.parent))
REPO = AQUI.parents[1]
INFRA = REPO / "infra" / "domotica"

from domotica import casa  # noqa: E402
from domotica.instalar import (completa, enlazar, nombrar,  # noqa: E402
                               pendientes_de_nombre)
from domotica.reglas import Ajustes, Reglas, es_de_noche  # noqa: E402
from ha import comprobar as C  # noqa: E402
from mqtt import broker_local  # noqa: E402

T0 = datetime(2026, 12, 3, 12, 0)
con_broker = pytest.mark.skipif(not broker_local.disponible(),
                                reason="Mosquitto no está instalado")


def avisos(acciones):
    return [a.datos for a in acciones if a.tipo == "aviso"]


# --- Reglas (lógica pura) ---
def test_r1_ventana_abierta_con_frio_avisa_una_vez():
    r = Reglas()
    assert r.estado(casa.SENSOR, {"temperature": 17.0,
                                  "contact": False}, T0) == []
    assert avisos(r.reloj(T0 + timedelta(minutes=1))) == []
    a = avisos(r.reloj(T0 + timedelta(minutes=2)))
    assert len(a) == 1 and "17,0 °C" in a[0]
    assert avisos(r.reloj(T0 + timedelta(minutes=5))) == []   # una vez
    r.estado(casa.SENSOR, {"contact": True}, T0 + timedelta(minutes=6))
    r.estado(casa.SENSOR, {"contact": False}, T0 + timedelta(minutes=7))
    assert avisos(r.reloj(T0 + timedelta(minutes=9)))      # se rearma


def test_r1_sin_frio_no_avisa():
    r = Reglas()
    r.estado(casa.SENSOR, {"temperature": 22.0, "contact": False}, T0)
    assert not any("Ventana" in x for x in
                   avisos(r.reloj(T0 + timedelta(minutes=30))))


@pytest.mark.parametrize("hora,noche", [(23, True), (2, True),
                                        (7, False), (12, False)])
def test_noche_cruza_la_medianoche(hora, noche):
    assert es_de_noche(T0.replace(hour=hora), (23, 7)) is noche
    assert es_de_noche(T0.replace(hour=hora), (1, 5)) is \
        (1 <= hora < 5)


def test_r2_luz_nocturna_solo_al_encender():
    r, noche = Reglas(), T0.replace(hour=23, minute=30)
    acc = r.estado(casa.LUZ, {"state": "ON", "brightness": 254}, noche)
    assert [(a.tipo, a.destino, a.datos) for a in acc] == \
        [("poner", casa.LUZ, {"brightness": 50})]
    # ya encendida: si alguien la sube a mano, se respeta
    assert r.estado(casa.LUZ, {"state": "ON", "brightness": 200},
                    noche) == []
    r.estado(casa.LUZ, {"state": "OFF"}, noche)
    assert r.estado(casa.LUZ, {"state": "ON", "brightness": 254},
                    T0) == []                               # de día


def test_r3_humedad_con_histeresis():
    r = Reglas()
    assert avisos(r.estado(casa.SENSOR, {"humidity": 72}, T0))
    assert not avisos(r.estado(casa.SENSOR, {"humidity": 75}, T0))
    assert not avisos(r.estado(casa.SENSOR, {"humidity": 68}, T0))
    r.estado(casa.SENSOR, {"humidity": 60}, T0)          # se rearma
    assert avisos(r.estado(casa.SENSOR, {"humidity": 71}, T0))


def test_r4_sensor_callado():
    r = Reglas(Ajustes(periodo_s=300))
    r.estado(casa.SENSOR, {"temperature": 20.0}, T0)
    assert avisos(r.reloj(T0 + timedelta(seconds=900))) == []
    assert avisos(r.reloj(T0 + timedelta(seconds=901)))
    r.estado(casa.SENSOR, {"temperature": 20.0}, T0 +
             timedelta(seconds=1000))
    assert avisos(r.reloj(T0 + timedelta(seconds=1901)))  # se rearma


def test_r5_bateria():
    r = Reglas()
    assert avisos(r.estado(casa.SENSOR, {"battery": 19}, T0))
    assert not avisos(r.estado(casa.SENSOR, {"battery": 25}, T0))
    r.estado(casa.SENSOR, {"battery": 100}, T0)          # pila nueva
    assert avisos(r.estado(casa.SENSOR, {"battery": 15}, T0))


# --- Instalación, configuración y firmware ---
def test_pendientes_de_nombre():
    disp = [{"friendly_name": "0xaa", "ieee_address": "0xaa",
             "model_id": "LibroLuz73b"},
            {"friendly_name": casa.SENSOR, "ieee_address": "0xbb",
             "model_id": "LibroSensor73a"},
            {"friendly_name": "bombilla", "ieee_address": "0xcc",
             "model_id": "TRADFRI"}]
    assert pendientes_de_nombre(disp) == [("0xaa", "0xaa", casa.LUZ)]
    assert not completa(disp)


def test_firmware_anuncia_los_modelos_de_casa():
    vistos = set()
    for p in sorted((REPO / "proyectos").glob("74?-*/src/main.cpp")):
        vistos |= set(re.findall(r'"(Libro\w+73\w)"', p.read_text()))
    assert vistos == set(casa.MODELOS)


def test_periodo_del_sensor_coincide():
    cfg = (REPO / "proyectos" / "74a-sensor-habitacion" / "include" /
           "config.h").read_text()
    assert int(re.search(r"PERIODO_S = (\d+)", cfg).group(1)) == \
        casa.PERIODO_SENSOR_S


def test_configuracion_de_zigbee2mqtt():
    z = yaml.safe_load((INFRA / "zigbee2mqtt" /
                        "configuration.yaml").read_text())
    assert z["mqtt"]["base_topic"] == casa.BASE
    assert z["advanced"]["channel"] == 25              # capítulo 47
    assert z["homeassistant"]["enabled"] is True       # sintaxis 2.x
    assert z["advanced"]["network_key"] == "GENERATE"
    c = yaml.safe_load((INFRA / "compose.yaml").read_text())
    s = c["services"]["zigbee2mqtt"]
    assert s["image"].endswith(":2.14.4")
    puerto = z["serial"]["port"]
    assert any(d.endswith(":" + puerto) for d in s["devices"])
    assert "../homeassistant/compose.yaml" in c["include"]


def test_paquete_de_home_assistant():
    paq = C.leer(INFRA / "homeassistant" / "domotica.yaml")
    sensor, luz = (n.replace("/", "_") for n in (casa.SENSOR, casa.LUZ))
    conocidas = {f"binary_sensor.{sensor}_contact",
                 f"sensor.{sensor}_temperature",
                 f"sensor.{sensor}_humidity", f"light.{luz}"}
    citadas = {e for e, _ in C.citadas(paq, "domotica.yaml")}
    assert citadas == conocidas
    for a in paq["automation"]:
        assert all("trigger" in t and "platform" not in t
                   for t in a["triggers"])
        assert all("action" in x and "service" not in x
                   for x in a["actions"])


# --- Con Mosquitto y la Zigbee2MQTT simulada ---
@pytest.fixture
def red_sin_nombres():
    from domotica.casa_simulada import CasaSimulada
    from zigbee.z2m import Zigbee2MQTT
    with broker_local.BrokerLocal() as b:
        sim = CasaSimulada(b.puerto, nombrados=False)
        z = Zigbee2MQTT("127.0.0.1", b.puerto, casa.BASE)
        try:
            yield b, sim, z
        finally:
            z.cerrar()
            sim.cerrar()


def esperar(condicion, segundos=10.0):   # holgado: con la máquina cargada, 3 s no siempre bastan
    fin = time.monotonic() + segundos
    while time.monotonic() < fin:
        if condicion():
            return True
        time.sleep(0.02)
    return False


@con_broker
def test_puesta_en_marcha_y_enlace(red_sin_nombres):
    _, sim, z = red_sin_nombres
    assert not sim.pulsar()                    # aún sin enlace
    assert sorted(nombrar(z)) == sorted(casa.MODELOS.values())
    assert esperar(lambda: completa(z.dispositivos()))
    r = enlazar(z)
    assert r[0]["clusters"] == ["genOnOff"] and r[0]["failed"] == []
    assert sim.pulsar()                        # ahora la luz obedece
    assert esperar(lambda: z._ultimos.get(casa.LUZ, {})
                   .get("state") == "ON")


@con_broker
def test_motor_baja_la_luz_de_noche(red_sin_nombres):
    from domotica.motor import Motor
    _, sim, z = red_sin_nombres
    nombrar(z)
    enlazar(z)
    hora = [T0.replace(hour=23, minute=40)]
    m = Motor(z, reloj=lambda: hora[0])
    sim.pulsar()                               # el interruptor enciende
    assert esperar(lambda: sim.estados[casa.LUZ]["brightness"] == 50)
    sim.informar(casa.SENSOR, temperature=16.5, contact=False)
    assert esperar(lambda: m.reglas.abierta_desde is not None)
    hora[0] += timedelta(minutes=3)
    m.latido()
    assert any("Ventana" in t for t in m.avisos)


@con_broker
def test_puente_con_la_aplicacion_de_escritorio(red_sin_nombres):
    from domotica.puente_panel import PuentePanel
    from esp32pc import Orden, conectar
    b, sim, z = red_sin_nombres
    nombrar(z)
    assert esperar(lambda: completa(z.dispositivos()))
    p = PuentePanel("127.0.0.1", b.puerto)
    try:
        with conectar(f"mqtt://127.0.0.1:{b.puerto}/dormitorio") as t:
            time.sleep(1.0)                    # suscripciones hechas (holgado con la máquina cargada)
            sim.informar(casa.SENSOR, temperature=19.5)
            m = t.siguiente(plazo=10)
            assert m.temp == 19.5 and m.led is False
            r = t.enviar(Orden("led", 1))
            assert r.ok and r.texto == "ok led 1"
            assert sim.estados[casa.LUZ]["state"] == "ON"
            assert not t.enviar(Orden("periodo", 500)).ok
    finally:
        p.cerrar()


# --- Solución del ejercicio 13 ---
def test_solucion_e13_luz_olvidada():
    import importlib.util
    ruta = REPO / "soluciones" / "74-e13-luz-olvidada" / "luz_olvidada.py"
    spec = importlib.util.spec_from_file_location("luz_olvidada", ruta)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    r = m.ReglasR6()
    r.estado(casa.SENSOR, {"contact": True, "temperature": 21.0}, T0)
    r.estado(casa.LUZ, {"state": "ON", "brightness": 254}, T0)
    assert not any("sigue" in a for a in
                   avisos(r.reloj(T0 + timedelta(minutes=119))))
    hora = T0 + timedelta(hours=2)
    dados = avisos(r.estado(casa.SENSOR, {"contact": True}, hora))
    assert [a for a in dados + avisos(r.reloj(hora)) if "sigue" in a]
    assert not avisos(r.reloj(hora + timedelta(minutes=1)))   # una vez
    r.estado(casa.LUZ, {"state": "OFF"}, hora)
    r.estado(casa.LUZ, {"state": "ON"}, hora)
    noche = hora.replace(hour=21)                    # fuera de horario
    r.estado(casa.SENSOR, {"contact": True}, noche)
    assert not [a for a in avisos(r.reloj(noche)) if "sigue" in a]
