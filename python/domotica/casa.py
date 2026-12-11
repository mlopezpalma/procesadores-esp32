"""La instalación del capítulo 74 en datos: qué aparato es cada uno,
cómo se llama en Zigbee2MQTT y qué se enlaza con qué.

El modelo es el texto que cada firmware pone con
setManufacturerAndModel(); Zigbee2MQTT lo publica como «model_id» en
bridge/devices. Los nombres llevan la habitación delante: así los
temas se agrupan (zigbee2mqtt/dormitorio/#) y Home Assistant los
asigna a un área por su nombre.
"""
from __future__ import annotations

BASE = "zigbee2mqtt"
SENSOR, LUZ, INTERRUPTOR = ("dormitorio/sensor", "dormitorio/luz",
                            "dormitorio/interruptor")
MODELOS = {
    "LibroSensor73a": SENSOR,
    "LibroLuz73b": LUZ,
    "LibroInterruptor73c": INTERRUPTOR,
}
# (origen, destino, clusters): el interruptor manda On/Off a la luz
ENLACES = [(INTERRUPTOR, LUZ, ["genOnOff"])]
AVISOS = "domotica/avisos"          # donde publica el motor de reglas
PERIODO_SENSOR_S = 300              # el PERIODO_S del 74a
