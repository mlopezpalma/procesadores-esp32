"""Capítulo 74, ejercicio 13 — Regla R6, «luz olvidada».

Si la luz lleva encendida más de 2 horas entre las 9 y las 20 y la
ventana está cerrada, aviso una vez; se rearma al apagar la luz. Se
monta sobre Reglas sin tocarla: hereda y añade la regla.
"""
from __future__ import annotations

from datetime import datetime, timedelta

from domotica import casa
from domotica.reglas import Accion, Reglas

HORAS = 2


class ReglasR6(Reglas):
    def __init__(self, *args, **kw):
        super().__init__(*args, **kw)
        self.encendida_desde: datetime | None = None

    def _luz(self, c: dict, ahora: datetime) -> list[Accion]:
        if c.get("state") == "ON" and self.encendida_desde is None:
            self.encendida_desde = ahora
        elif c.get("state") == "OFF":
            self.encendida_desde = None
            self.avisos_dados.discard("olvidada")
        return super()._luz(c, ahora)

    def reloj(self, ahora: datetime) -> list[Accion]:
        acc = super().reloj(ahora)
        cerrada = self.sensor.get("contact", True)
        larga = self.encendida_desde is not None and \
            ahora - self.encendida_desde >= timedelta(hours=HORAS)
        if larga and cerrada and 9 <= ahora.hour < 20:
            acc += self._una_vez(
                "olvidada", f"La luz de {casa.LUZ} sigue encendida")
        return acc
