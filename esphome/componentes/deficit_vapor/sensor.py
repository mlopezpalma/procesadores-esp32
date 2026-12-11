# Capítulo 62 — Plataforma sensor del componente deficit_vapor.
# ESPHome lee este archivo al validar el YAML: CONFIG_SCHEMA dice
# qué claves admite y to_code() escribe el C++ que las aplica.
import esphome.codegen as cg
from esphome.components import sensor
import esphome.config_validation as cv
from esphome.const import STATE_CLASS_MEASUREMENT, UNIT_KILOPASCAL

DEPENDENCIES = ["sensor"]

CONF_TEMPERATURA = "temperatura"
CONF_HUMEDAD = "humedad"

ns = cg.esphome_ns.namespace("deficit_vapor")
DeficitVapor = ns.class_("DeficitVapor", cg.Component, sensor.Sensor)

CONFIG_SCHEMA = (
    sensor.sensor_schema(
        DeficitVapor,
        unit_of_measurement=UNIT_KILOPASCAL,
        accuracy_decimals=2,
        state_class=STATE_CLASS_MEASUREMENT,
        icon="mdi:water-percent",
    )
    .extend(
        {
            # ids de dos sensores que ya existen en el YAML
            cv.Required(CONF_TEMPERATURA): cv.use_id(sensor.Sensor),
            cv.Required(CONF_HUMEDAD): cv.use_id(sensor.Sensor),
        }
    )
    .extend(cv.COMPONENT_SCHEMA)
)


async def to_code(config):
    var = await sensor.new_sensor(config)
    await cg.register_component(var, config)
    temp = await cg.get_variable(config[CONF_TEMPERATURA])
    hum = await cg.get_variable(config[CONF_HUMEDAD])
    cg.add(var.set_fuentes(temp, hum))
