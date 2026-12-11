"""Capítulo 62 — Interruptor (el relé) de la integración libro_placa."""
from __future__ import annotations

from homeassistant.components.switch import SwitchEntity
from homeassistant.helpers.dispatcher import async_dispatcher_connect

from .const import DOMAIN, SENAL


async def async_setup_platform(hass, config, async_add_entities,
                               discovery_info=None):
    if discovery_info is None:
        return
    async_add_entities([Rele(hass.data[DOMAIN])])


class Rele(SwitchEntity):
    _attr_should_poll = False
    _attr_name = "Placa WS relé"
    _attr_unique_id = "libro_placa_rele"

    def __init__(self, placa):
        self._placa = placa

    async def async_added_to_hass(self) -> None:
        self.async_on_remove(async_dispatcher_connect(
            self.hass, SENAL, self.async_write_ha_state))

    @property
    def available(self) -> bool:
        return bool(self._placa.estado)

    @property
    def is_on(self) -> bool | None:
        return self._placa.estado.get("rele")

    async def async_turn_on(self, **kwargs) -> None:
        await self._placa.poner_rele("ON")   # el estado llega por WS

    async def async_turn_off(self, **kwargs) -> None:
        await self._placa.poner_rele("OFF")
