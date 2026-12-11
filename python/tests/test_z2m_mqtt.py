"""Control de Zigbee2MQTT desde Python, probado contra un Mosquitto local (capítulo 48).

Cada prueba arranca su Mosquitto en un puerto libre y un puente simulado
(zigbee.z2m_simulado) que contesta en los mismos temas que Zigbee2MQTT 2.x.
Así se prueba el cliente zigbee.z2m sin radio ni coordinador.
"""
from __future__ import annotations

import sys
import threading
from pathlib import Path

import pytest

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI.parent))

from mqtt import broker_local  # noqa: E402
from mqtt.broker_local import BrokerLocal  # noqa: E402
from zigbee.z2m import ErrorZ2M, Zigbee2MQTT, main  # noqa: E402
from zigbee.z2m_simulado import PuenteSimulado  # noqa: E402

pytestmark = pytest.mark.skipif(not broker_local.disponible(), reason="Mosquitto no está instalado")


@pytest.fixture
def red():
    with BrokerLocal() as b:
        puente = PuenteSimulado(b.puerto)
        cliente = Zigbee2MQTT("127.0.0.1", b.puerto)
        try:
            yield b, puente, cliente
        finally:
            cliente.cerrar()
            puente.cerrar()


def test_puente_en_linea_y_dispositivos(red):
    _, _, z = red
    assert z.estado_puente() == "online"                 # retenido: llega aunque el puente arrancó antes
    nombres = {d["friendly_name"] for d in z.dispositivos()}
    assert {"Coordinator", "salon/bombilla", "jardin/sensor", "cocina/contador"} <= nombres


def test_permitir_union_con_transaccion(red):
    _, puente, z = red
    assert z.permitir_union(120) == {"time": 120}
    assert puente.union == 120
    assert z.permitir_union(0) == {"time": 0}            # 0 cierra la red
    with pytest.raises(ErrorZ2M, match="Invalid payload"):
        z.permitir_union(300)                            # fuera de 0…254


def test_encender_regular_y_leer(red):
    _, _, z = red
    z.poner("salon/bombilla", state="ON", brightness=128)
    est = z.estado("salon/bombilla")
    assert est["state"] == "ON" and est["brightness"] == 128
    z.poner("salon/bombilla", state="TOGGLE")
    assert z.leer("salon/bombilla", "state") == "OFF"


def test_informe_del_sensor_llega_al_oyente(red):
    _, puente, z = red
    recibido = threading.Event()
    valores = []
    z.al_cambiar("jardin/sensor", lambda e: (valores.append(e["temperature"]), recibido.set()))
    puente.informar("jardin/sensor", temperature=19.25)
    assert recibido.wait(3)
    assert valores[-1] == 19.25


def test_contador_del_cluster_propio(red):
    _, puente, z = red
    puente.informar("cocina/contador", pulsos=17)
    assert z.estado("cocina/contador")["pulsos"] == 17
    z.poner("cocina/contador", periodo=30)
    assert z.leer("cocina/contador", "periodo") == 30


def test_linea_de_ordenes(red, capsys):
    b, _, _ = red
    assert main(["--puerto", str(b.puerto), "dispositivos"]) == 0
    assert "salon/bombilla" in capsys.readouterr().out
    assert main(["--puerto", str(b.puerto), "poner", "salon/bombilla", "state=ON", "brightness=200"]) == 0


def test_codigo_de_instalacion_y_ota(red):
    _, _, z = red
    # Código de AN1089 con su CRC (C3B5): el puente lo acepta; con un bit cambiado, no
    bueno = "83FED3407A939723A5C639B26916D505C3B5"
    assert z.anadir_codigo_instalacion(bueno)["value"] == bueno
    with pytest.raises(ErrorZ2M, match="Invalid install code"):
        z.anadir_codigo_instalacion("83FED3407A939723A5C639B26916D504C3B5")
    r = z.actualizar_ota("salon/bombilla", url="data/ota/libro.ota")
    assert r["to"]["file_version"] > r["from"]["file_version"]
    with pytest.raises(ErrorZ2M, match="does not exist"):
        z.actualizar_ota("no/existe")


def test_automatizacion_con_histeresis(red):
    import time
    from zigbee.automatizacion import Automatismo, decidir
    # Casos límite de la histéresis, sin red
    assert decidir(17.9, False) is True
    assert decidir(18.2, True) is True and decidir(18.2, False) is False
    assert decidir(18.6, True) is False
    _, puente, z = red
    Automatismo(z, "jardin/sensor", "salon/bombilla")
    for temp, esperado in ((17.5, "ON"), (18.3, "ON"), (19.0, "OFF")):
        puente.informar("jardin/sensor", temperature=temp)
        fin = time.monotonic() + 3
        while puente.estados["salon/bombilla"]["state"] != esperado:
            assert time.monotonic() < fin, (temp, esperado)
            time.sleep(0.02)
