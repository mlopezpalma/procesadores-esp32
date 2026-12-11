"""Automatizaciones de la casa como lógica pura (capítulo 74).

Cada regla recibe el estado que publica Zigbee2MQTT y la hora, y
devuelve acciones; no habla con la red. Así se prueban con pytest
haciendo pasar el tiempo a mano, y el mismo código lo ejecuta el
motor (motor.py) contra Zigbee2MQTT de verdad. Las mismas reglas
están escritas para Home Assistant en infra/domotica/homeassistant.

  R1 Ventana abierta más de N minutos con frío fuera de lo normal
     dentro: aviso, una vez por apertura.
  R2 Luz nocturna: si la luz se enciende de noche con mucho brillo,
     se baja (el interruptor la enciende sin pasar por aquí).
  R3 Humedad alta, con histéresis: aviso al pasar de HR_ALTA, se
     rearma al bajar de HR_BAJA.
  R4 Sensor callado más de tres periodos: aviso (pila o alcance).
  R5 Batería baja, con histéresis.
Claves de Zigbee2MQTT: contact (true = cerrado), temperature,
humidity, battery, state (ON/OFF) y brightness (0…254).
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timedelta

from . import casa


@dataclass
class Accion:
    tipo: str                 # «poner» (orden a Z2M) o «aviso»
    destino: str = ""         # nombre del aparato en Z2M
    datos: dict | str = field(default_factory=dict)


@dataclass
class Ajustes:
    frio_c: float = 18.0
    ventana_min: float = 2.0
    hr_alta: float = 70.0
    hr_baja: float = 65.0
    noche: tuple[int, int] = (23, 7)   # de las 23 a las 7
    brillo_noche: int = 50             # de 254
    bateria_baja: int = 20
    bateria_ok: int = 30
    periodo_s: float = casa.PERIODO_SENSOR_S


def coma(x: float, dec: int = 1) -> str:
    """21.5 → «21,5»: coma decimal, como en el resto del libro."""
    return f"{x:.{dec}f}".replace(".", ",")


def es_de_noche(h: datetime, noche: tuple[int, int]) -> bool:
    ini, fin = noche
    return h.hour >= ini or h.hour < fin if ini > fin else \
        ini <= h.hour < fin


class Reglas:
    def __init__(self, ajustes: Ajustes | None = None):
        self.a = ajustes or Ajustes()
        self.sensor: dict = {}
        self.abierta_desde: datetime | None = None
        self.avisos_dados: set[str] = set()
        self.ultimo_informe: datetime | None = None
        self.luz_encendida = False

    def _una_vez(self, clave: str, texto: str) -> list[Accion]:
        if clave in self.avisos_dados:
            return []
        self.avisos_dados.add(clave)
        return [Accion("aviso", datos=texto)]

    def estado(self, nombre: str, carga: dict, ahora: datetime
               ) -> list[Accion]:
        """Un estado nuevo de un aparato (zigbee2mqtt/<nombre>)."""
        if nombre == casa.SENSOR:
            return self._sensor(carga, ahora)
        if nombre == casa.LUZ:
            return self._luz(carga, ahora)
        return []

    def _sensor(self, c: dict, ahora: datetime) -> list[Accion]:
        self.sensor.update(c)
        self.ultimo_informe = ahora
        self.avisos_dados.discard("silencio")
        acc = []
        if c.get("contact") is False and self.abierta_desde is None:
            self.abierta_desde = ahora                     # R1
        elif c.get("contact") is True:
            self.abierta_desde = None
            self.avisos_dados.discard("ventana")
        hr = c.get("humidity")                             # R3
        if hr is not None and hr > self.a.hr_alta:
            acc += self._una_vez("humedad",
                                 f"Humedad del {hr:.0f} %: ventila")
        elif hr is not None and hr < self.a.hr_baja:
            self.avisos_dados.discard("humedad")
        bat = c.get("battery")                             # R5
        if bat is not None and bat < self.a.bateria_baja:
            acc += self._una_vez("bateria",
                                 f"Batería del sensor al {bat:.0f} %")
        elif bat is not None and bat > self.a.bateria_ok:
            self.avisos_dados.discard("bateria")
        return acc + self.reloj(ahora)

    def _luz(self, c: dict, ahora: datetime) -> list[Accion]:
        encendida = c.get("state") == "ON"                 # R2
        acc = []
        if encendida and not self.luz_encendida and \
                es_de_noche(ahora, self.a.noche) and \
                c.get("brightness", 254) > self.a.brillo_noche:
            acc.append(Accion("poner", casa.LUZ,
                              {"brightness": self.a.brillo_noche}))
        self.luz_encendida = encendida
        return acc

    def reloj(self, ahora: datetime) -> list[Accion]:
        """Lo que depende del paso del tiempo: R1 y R4."""
        acc = []
        t = self.sensor.get("temperature")
        if self.abierta_desde is not None and t is not None and \
                t < self.a.frio_c and ahora - self.abierta_desde >= \
                timedelta(minutes=self.a.ventana_min):
            acc += self._una_vez(
                "ventana", f"Ventana abierta y {coma(t)} °C: ciérrala")
        if self.ultimo_informe is not None and ahora - \
                self.ultimo_informe > timedelta(seconds=3 *
                                                self.a.periodo_s):
            acc += self._una_vez("silencio",
                                 "El sensor no informa: pila o alcance")
        return acc
