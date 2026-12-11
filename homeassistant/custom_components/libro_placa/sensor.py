"""Capítulo 62 — Sensor de la integración libro_placa."""
from __future__ import annotations

from homeassistant.components.sensor import (
    SensorDeviceClass, SensorEntity, SensorStateClass)
from homeassistant.const import UnitOfTemperature
from homeassistant.helpers.dispatcher import async_dispatcher_connect

from .const import DOMAIN, SENAL


async def async_setup_platform(hass, config, async_add_entities,
                               discovery_info=None):
    if discovery_info is None:      # solo desde __init__.py
        return
    async_add_entities([TemperaturaInterna(hass.data[DOMAIN])])


class TemperaturaInterna(SensorEntity):
    _attr_should_poll = False       # la placa avisa sola
    _attr_name = "Placa WS temperatura interna"
    _attr_unique_id = "libro_placa_temperatura_interna"
    _attr_device_class = SensorDeviceClass.TEMPERATURE
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_native_unit_of_measurement = UnitOfTemperature.CELSIUS

    def __init__(self, placa):
        self._placa = placa

    async def async_added_to_hass(self) -> None:
        self.async_on_remove(async_dispatcher_connect(
            self.hass, SENAL, self.async_write_ha_state))

    @property
    def available(self) -> bool:
        return bool(self._placa.estado)

    @property
    def native_value(self):
        return self._placa.estado.get("temp")
