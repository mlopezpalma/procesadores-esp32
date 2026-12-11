"""Capítulo 62 — Integración propia: la placa 62a por WebSocket.

En configuration.yaml:
    libro_placa:
      host: placa-api.local
      ficha: !secret placa_api_ficha
La placa avisa al momento de cada cambio («local_push»): Home
Assistant no tiene que preguntar cada pocos segundos.
"""
from __future__ import annotations

import asyncio
import logging

import aiohttp
import voluptuous as vol

from homeassistant.const import CONF_HOST, Platform
from homeassistant.core import HomeAssistant
from homeassistant.helpers import config_validation as cv, discovery
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.dispatcher import async_dispatcher_send
from homeassistant.helpers.typing import ConfigType

from .const import CONF_FICHA, DOMAIN, ESPERA_RECONEXION_S, SENAL
from .protocolo import cuerpo_rele, leer_estado, mensaje_auth

_LOGGER = logging.getLogger(__name__)

CONFIG_SCHEMA = vol.Schema(
    {DOMAIN: vol.Schema({vol.Required(CONF_HOST): cv.string,
                         vol.Required(CONF_FICHA): cv.string})},
    extra=vol.ALLOW_EXTRA)


class Placa:
    """Conexión con una placa 62a y su último estado."""

    def __init__(self, hass: HomeAssistant, host: str, ficha: str):
        self.hass, self.host, self.ficha = hass, host, ficha
        self.estado: dict = {}      # vacío = no disponible

    async def escuchar(self) -> None:
        sesion = async_get_clientsession(self.hass)
        while True:
            try:
                async with sesion.ws_connect(
                        f"http://{self.host}/ws", heartbeat=30) as ws:
                    await ws.send_str(mensaje_auth(self.ficha))
                    async for m in ws:
                        if m.type != aiohttp.WSMsgType.TEXT:
                            break
                        if (e := leer_estado(m.data)) is not None:
                            self.estado = e
                            async_dispatcher_send(self.hass, SENAL)
            except (aiohttp.ClientError, asyncio.TimeoutError) as err:
                _LOGGER.warning("Placa %s: %s", self.host, err)
            self.estado = {}
            async_dispatcher_send(self.hass, SENAL)
            await asyncio.sleep(ESPERA_RECONEXION_S)

    async def poner_rele(self, valor: str) -> None:
        sesion = async_get_clientsession(self.hass)
        async with sesion.post(
                f"http://{self.host}/api/rele", data=cuerpo_rele(valor),
                headers={"Authorization": f"Bearer {self.ficha}"},
                timeout=aiohttp.ClientTimeout(total=5)) as r:
            r.raise_for_status()


async def async_setup(hass: HomeAssistant, config: ConfigType) -> bool:
    conf = config[DOMAIN]
    placa = Placa(hass, conf[CONF_HOST], conf[CONF_FICHA])
    hass.data[DOMAIN] = placa
    hass.async_create_background_task(placa.escuchar(), "libro_placa")
    for plataforma in (Platform.SENSOR, Platform.SWITCH):
        hass.async_create_task(discovery.async_load_platform(
            hass, plataforma, DOMAIN, {}, config))
    return True
