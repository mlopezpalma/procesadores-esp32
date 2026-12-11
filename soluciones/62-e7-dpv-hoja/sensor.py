# Capítulo 62, ejercicio 7 — sensor.py con la clave opcional
# diferencia_hoja (°C, por defecto 0). El C++ guarda el valor con
# set_diferencia_hoja() y lo pasa como tercer argumento de
# deficit_kpa().
import esphome.codegen as cg
from esphome.components import sensor
import esphome.config_validation as cv
from esphome.const import STATE_CLASS_MEASUREMENT, UNIT_KILOPASCAL

DEPENDENCIES = ["sensor"]

CONF_TEMPERATURA = "temperatura"
CONF_HUMEDAD = "humedad"
CONF_DIFERENCIA_HOJA = "diferencia_hoja"

ns = cg.esphome_ns.namespace("deficit_vapor")
DeficitVapor = ns.class_("DeficitVapor", cg.Component, sensor.Sensor)

CONFIG_SCHEMA = (
    sensor.sensor_schema(DeficitVapor,
                         unit_of_measurement=UNIT_KILOPASCAL,
                         accuracy_decimals=2,
                         state_class=STATE_CLASS_MEASUREMENT)
    .extend({
        cv.Required(CONF_TEMPERATURA): cv.use_id(sensor.Sensor),
        cv.Required(CONF_HUMEDAD): cv.use_id(sensor.Sensor),
        cv.Optional(CONF_DIFERENCIA_HOJA, default=0.0):
            cv.float_range(min=-10, max=10),
    })
    .extend(cv.COMPONENT_SCHEMA)
)


async def to_code(config):
    var = await sensor.new_sensor(config)
    await cg.register_component(var, config)
    temp = await cg.get_variable(config[CONF_TEMPERATURA])
    hum = await cg.get_variable(config[CONF_HUMEDAD])
    cg.add(var.set_fuentes(temp, hum))
    cg.add(var.set_diferencia_hoja(config[CONF_DIFERENCIA_HOJA]))
