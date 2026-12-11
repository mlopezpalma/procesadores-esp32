"""Capítulo 62, ejercicio 6 — sensor.py de libro_placa con el RSSI.

Solo cambia este archivo: el RSSI ya llega en el estado que
protocolo.leer_estado() devuelve («rssi»).
"""
from __future__ import annotations

from homeassistant.components.sensor import (
    SensorDeviceClass, SensorEntity, SensorStateClass)
from homeassistant.const import (
    SIGNAL_STRENGTH_DECIBELS_MILLIWATT, EntityCategory, UnitOfTemperature)
from homeassistant.helpers.dispatcher import async_dispatcher_connect

from .const import DOMAIN, SENAL


async def async_setup_platform(hass, config, async_add_entities,
                               discovery_info=None):
    if discovery_info is None:
        return
    placa = hass.data[DOMAIN]
    async_add_entities([TemperaturaInterna(placa), Senal(placa)])


class _DeLaPlaca(SensorEntity):
    _attr_should_poll = False
    _clave = ""                     # campo del estado de la placa

    def __init__(self, placa):
        self._placa = placa

    async def async_added_to_hass(self) -> None:
        self.async_on_remove(async_dispatcher_connect(
            self.hass, SENAL, self.async_write_ha_state))

    @property
    def available(self) -> bool:
        return self._placa.estado.get(self._clave) is not None

    @property
    def native_value(self):
        return self._placa.estado.get(self._clave)


class TemperaturaInterna(_DeLaPlaca):
    _clave = "temp"
    _attr_name = "Placa WS temperatura interna"
    _attr_unique_id = "libro_placa_temperatura_interna"
    _attr_device_class = SensorDeviceClass.TEMPERATURE
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_native_unit_of_measurement = UnitOfTemperature.CELSIUS


class Senal(_DeLaPlaca):
    _clave = "rssi"
    _attr_name = "Placa WS señal"
    _attr_unique_id = "libro_placa_senal"
    _attr_device_class = SensorDeviceClass.SIGNAL_STRENGTH
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_native_unit_of_measurement = (
        SIGNAL_STRENGTH_DECIBELS_MILLIWATT)
    _attr_entity_category = EntityCategory.DIAGNOSTIC
