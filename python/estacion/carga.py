"""La carga MQTT de la estación 73a: leerla, comprobarla y guardarla.

Tema: libro/<placa>/meteo, retenido y con QoS 1. Carga JSON plana:
  {"t": 21.53, "hr": 48.2, "p": 1013.2, "co2": 612, "lux": 340,
   "vbat": 3.94, "rssi": -61, "n": 1234, "ms": 812}
t en °C, hr en %, p en hPa, co2 en ppm, lux en lx, vbat en V,
rssi en dBm, n el número de despertar y ms lo que estuvo despierta
la placa en el ciclo anterior. Un sensor que falta no se envía:
la clave no aparece (nunca un 0 ni un NaN, que se tomarían por
medidas).
"""
from __future__ import annotations

import json
import math
from dataclasses import dataclass

from ha.psicrometria import punto_rocio
from series.protocolo_lineas import linea

# Rango válido de cada campo (hojas de datos del capítulo 20 y de la
# celda de litio); fuera de él, el dato no se guarda.
RANGOS = {
    "t": (-40.0, 85.0), "hr": (0.0, 100.0), "p": (300.0, 1100.0),
    "co2": (0, 40000), "lux": (0.0, 130000.0), "vbat": (2.5, 4.5),
    "rssi": (-100, 0), "n": (0, 2**32 - 1), "ms": (0, 60000),
}
ENTEROS = {"co2", "rssi", "n", "ms"}


@dataclass
class Medida:
    placa: str
    campos: dict
    descartados: list[str]

    def rocio(self) -> float | None:
        """Punto de rocío (°C), si hay temperatura y humedad."""
        t, hr = self.campos.get("t"), self.campos.get("hr")
        if t is None or not hr:
            return None
        return punto_rocio(t, hr)


def leer(tema: str, carga: bytes | str) -> Medida | None:
    """None si el tema o la carga no son de una estación."""
    partes = tema.split("/")
    if len(partes) != 3 or partes[0] != "libro" or partes[2] != "meteo":
        return None
    try:
        d = json.loads(carga)
    except ValueError:
        return None
    if not isinstance(d, dict):
        return None
    campos, malos = {}, []
    for k, v in d.items():
        if k not in RANGOS or isinstance(v, bool) or \
                not isinstance(v, (int, float)) or not math.isfinite(v):
            malos.append(k)
            continue
        lo, hi = RANGOS[k]
        if not lo <= v <= hi:
            malos.append(k)
            continue
        campos[k] = int(v) if k in ENTEROS else float(v)
    if not campos:
        return None
    return Medida(partes[1], campos, malos)


def a_linea(m: Medida, marca_ns: int | None = None) -> str:
    """Protocolo de líneas: medida «meteo», etiqueta «placa». Es lo
    mismo que guarda el Telegraf de infra/estacion, salvo que
    Telegraf guarda los enteros como reales."""
    campos = dict(m.campos)
    r = m.rocio()
    if r is not None:
        campos["rocio"] = round(r, 2)
    return linea("meteo", {"placa": m.placa}, campos, marca_ns)
