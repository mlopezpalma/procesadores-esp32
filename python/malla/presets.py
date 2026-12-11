"""Presets de módem de Meshtastic y su tiempo en el aire (capítulo 51).

modemPresetToParams() (src/mesh/MeshRadio.h, firmware 2.7.26): ancho de
banda en kHz, factor de dispersión y tasa de codificación como
denominador (5 = 4/5, 8 = 4/8). Meshtastic emite con un preámbulo de 16
símbolos (RadioInterface.h), cabecera explícita, CRC y palabra de
sincronía 0x2b (RadioLibInterface.h). Región EU_868
(RadioInterface.cpp): 869,4–869,65 MHz, ciclo del 10 % y 27 dBm.
"""
from __future__ import annotations

import math
from dataclasses import dataclass

from lora.aire import duracion_simbolo, tasa_bits, tiempo_en_aire_sx126x

PREAMBULO = 16
CABECERA_MESHTASTIC = 16   # bytes (MESHTASTIC_HEADER_LENGTH)

PRESETS = {                # nombre: (BW kHz, SF, CR como denominador)
    "ShortTurbo": (500, 7, 5),
    "ShortFast": (250, 7, 5),
    "ShortSlow": (250, 8, 5),
    "MediumFast": (250, 9, 5),
    "MediumSlow": (250, 10, 5),
    "LongTurbo": (500, 11, 8),
    "LongFast": (250, 11, 5),
    "LongModerate": (125, 11, 8),
    "LongSlow": (125, 12, 8),
}


@dataclass(frozen=True)
class Region:
    nombre: str
    f_inicio_mhz: float
    f_fin_mhz: float
    ciclo_pct: float
    potencia_dbm: int


EU_868 = Region("EU_868", 869.4, 869.65, 10, 27)


def tiempo_en_aire(preset: str, bytes_datos: int) -> float:
    """Segundos en el aire: bytes_datos cifrados + 16 de cabecera."""
    bw, sf, cr = PRESETS[preset]
    pl = bytes_datos + CABECERA_MESHTASTIC
    return tiempo_en_aire_sx126x(pl, sf, bw * 1e3, cr,
                                 preambulo=PREAMBULO)


def tasa(preset: str) -> float:
    bw, sf, cr = PRESETS[preset]
    return tasa_bits(sf, bw * 1e3, cr)


def canales(region: Region, preset: str) -> int:
    """Canales que caben: ancho de la región entre el de banda."""
    bw = PRESETS[preset][0]
    ancho_khz = (region.f_fin_mhz - region.f_inicio_mhz) * 1000
    return int(math.floor(ancho_khz / bw + 1e-9))


def frecuencia_canal(region: Region, preset: str, n: int = 0) -> float:
    """freq = freqStart + bw/2000 + n·bw/1000, en MHz."""
    bw = PRESETS[preset][0]
    return region.f_inicio_mhz + bw / 2000 + n * bw / 1000


def ranura_ms(preset: str) -> float:
    """Ranura de contienda (computeSlotTimeMsec): CAD de 2,25 símbolos
    más 7,6 ms de propagación, conmutación y proceso MAC."""
    bw, sf, _ = PRESETS[preset]
    ts_ms = duracion_simbolo(sf, bw * 1e3) * 1e3
    return 2.25 * ts_ms + 0.2 + 0.4 + 7
