"""Física del enlace LoRa: tiempo en el aire, sensibilidad y alcance.

Fuentes de las fórmulas:
- Tiempo en el aire del SX1276/77/78/79: hoja de datos de Semtech,
  rev. 7 (mayo de 2020), apartado 4.1.1.7 «Time on air». Es la misma
  ecuación de la nota AN1200.13 («LoRa Modem Designer's Guide»).
- Tiempo en el aire del SX1261/2: hoja de datos rev. 1.2 (junio de
  2019), apartado 6.1.4 «LoRa Time-on-Air», con su caso para SF5 y SF6.
- SNR mínima del demodulador: tabla 13 de la hoja del SX1276.
- Sensibilidad del SX1276 (banda 1, 862–1020 MHz): tabla 10,
  RFS_L125_HF, RFS_L250_HF y RFS_L500_HF.
- La optimización de baja tasa (LowDataRateOptimize) «es obligatoria
  cuando la duración del símbolo supera 16 ms» (hoja del SX1276).

Unidades del SI (s, Hz, m), salvo los decibelios, que van en el nombre.
"""
from __future__ import annotations

import math

C = 299_792_458.0            # velocidad de la luz, m/s
K_BOLTZMANN = 1.380649e-23   # J/K (valor exacto del SI desde 2019)
T0 = 290.0                   # temperatura de referencia del ruido, K

# SNR mínima que demodula el SX1276 (tabla 13), en dB
SNR_LIMITE_DB = {6: -5.0, 7: -7.5, 8: -10.0, 9: -12.5,
                 10: -15.0, 11: -17.5, 12: -20.0}

# Sensibilidad típica del SX1276, banda 1 (tabla 10), en dBm
SENSIBILIDAD_SX1276_DBM = {
    125: {6: -118, 7: -123, 8: -126, 9: -129, 10: -132, 11: -133,
          12: -136},
    250: {6: -115, 7: -120, 8: -123, 9: -125, 10: -128, 11: -130,
          12: -133},
    500: {6: -111, 7: -116, 8: -119, 9: -122, 10: -125, 11: -128,
          12: -130},
}

# Sensibilidad del SX1262 con ganancia reforzada (tabla 3-8, RXS_LB)
SENSIBILIDAD_SX1262_DBM = {
    125: {7: -124, 12: -137},
    250: {7: -121, 12: -134},
    500: {7: -117, 12: -129},
}


def duracion_simbolo(sf: int, bw_hz: float) -> float:
    """Ts = 2^SF/BW: 2^SF chips por símbolo y un chip por hercio."""
    return (2 ** sf) / bw_hz


def ldro_necesaria(sf: int, bw_hz: float) -> bool:
    """Baja tasa obligatoria si el símbolo dura más de 16 ms."""
    return duracion_simbolo(sf, bw_hz) > 16e-3


def _cr_indice(cr: int) -> int:
    """Admite la tasa como índice 1–4 (4/5…4/8) o denominador 5–8."""
    if 1 <= cr <= 4:
        return cr
    if 5 <= cr <= 8:
        return cr - 4
    raise ValueError(f"tasa de codificación no válida: {cr}")


def simbolos_carga_sx127x(pl, sf, cr=1, crc=True, explicita=True,
                          ldro=None, bw_hz=125e3) -> int:
    """n_payload del SX1276: 8 + max(ceil(num/den)·(CR + 4), 0)."""
    if not 0 <= pl <= 255:
        raise ValueError("la carga útil va de 0 a 255 bytes")
    cr = _cr_indice(cr)
    de = int(ldro_necesaria(sf, bw_hz) if ldro is None else ldro)
    ih = 0 if explicita else 1
    num = 8 * pl - 4 * sf + 28 + 16 * int(crc) - 20 * ih
    den = 4 * (sf - 2 * de)
    return 8 + max(math.ceil(num / den) * (cr + 4), 0)


def tiempo_en_aire_sx127x(pl, sf, bw_hz, cr=1, preambulo=8, crc=True,
                          explicita=True, ldro=None) -> float:
    """T = (n_preamble + 4,25)·Ts + n_payload·Ts, en segundos."""
    ts = duracion_simbolo(sf, bw_hz)
    n = simbolos_carga_sx127x(pl, sf, cr, crc, explicita, ldro, bw_hz)
    return (preambulo + 4.25) * ts + n * ts


def tiempo_en_aire_sx126x(pl, sf, bw_hz, cr=1, preambulo=8, crc=True,
                          explicita=True, ldro=None) -> float:
    """ToA = 2^SF/BW · N_symbol del SX1261/2, con SF5 y SF6 aparte."""
    cr = _cr_indice(cr)
    n_crc = 16 if crc else 0
    n_cab = 20 if explicita else 0
    de = ldro_necesaria(sf, bw_hz) if ldro is None else ldro
    if sf in (5, 6):
        num = 8 * pl + n_crc - 4 * sf + n_cab
        bloques = math.ceil(max(num, 0) / (4 * sf))
        n = preambulo + 6.25 + 8 + bloques * (cr + 4)
    else:
        num = 8 * pl + n_crc - 4 * sf + 8 + n_cab
        den = 4 * (sf - 2) if de else 4 * sf
        bloques = math.ceil(max(num, 0) / den)
        n = preambulo + 4.25 + 8 + bloques * (cr + 4)
    return duracion_simbolo(sf, bw_hz) * n


def tasa_bits(sf: int, bw_hz: float, cr: int = 1) -> float:
    """Bit/s: SF bits por símbolo, Rs = BW/2^SF y código 4/(4+CR)."""
    return sf * bw_hz / 2 ** sf * 4 / (4 + _cr_indice(cr))


def piso_ruido_dbm(bw_hz: float, t_k: float = T0) -> float:
    """Ruido térmico kTB en dBm: −174 dBm/Hz a 290 K + 10·log₁₀(BW)."""
    return 10 * math.log10(K_BOLTZMANN * t_k * bw_hz / 1e-3)


def sensibilidad_teorica_dbm(sf: int, bw_hz: float, nf_db: float):
    """S = kTB + NF + SNR_límite(SF)."""
    return piso_ruido_dbm(bw_hz) + nf_db + SNR_LIMITE_DB[sf]


def figura_ruido_implicita_db(sf: int, bw_khz: int = 125) -> float:
    """NF que se deduce de la tabla 10: NF = S − kTB − SNR_límite."""
    s = SENSIBILIDAD_SX1276_DBM[bw_khz][sf]
    return s - piso_ruido_dbm(bw_khz * 1e3) - SNR_LIMITE_DB[sf]


def longitud_onda(f_hz: float) -> float:
    return C / f_hz


def perdidas_espacio_libre_db(d_m: float, f_hz: float) -> float:
    """Friis: L = 20·log₁₀(4π·d/λ). Válida en campo lejano (d ≫ λ)."""
    return 20 * math.log10(4 * math.pi * d_m / longitud_onda(f_hz))


def distancia_espacio_libre(perdidas_db: float, f_hz: float) -> float:
    """Distancia a la que el espacio libre consume esas pérdidas."""
    lam = longitud_onda(f_hz)
    return lam / (4 * math.pi) * 10 ** (perdidas_db / 20)


def distancia_exponente(perdidas_db, f_hz, n, d0_m=1.0) -> float:
    """Log-distancia: L(d) = L(d0) + 10·n·log₁₀(d/d0); despeja d."""
    l0 = perdidas_espacio_libre_db(d0_m, f_hz)
    return d0_m * 10 ** ((perdidas_db - l0) / (10 * n))


def balance_enlace_db(pt_dbm, gt_dbi, gr_dbi, sens_dbm, cables_db=0.0):
    """Pérdidas admisibles entre antenas: Pt + Gt + Gr − cables − S."""
    return pt_dbm + gt_dbi + gr_dbi - cables_db - sens_dbm


def radio_fresnel(d1_m, d2_m, f_hz, n=1) -> float:
    """Radio de la zona n de Fresnel: rₙ = √(n·λ·d1·d2/(d1 + d2))."""
    lam = longitud_onda(f_hz)
    return math.sqrt(n * lam * d1_m * d2_m / (d1_m + d2_m))


def abultamiento_tierra(d1_m, d2_m, k=4 / 3, r_m=6_371_000.0) -> float:
    """Altura de la Tierra sobre la cuerda: h = d1·d2/(2·k·R).
    k = 4/3 representa la refracción de la atmósfera estándar."""
    return d1_m * d2_m / (2 * k * r_m)


def horizonte_radio(h1_m, h2_m, k=4 / 3, r_m=6_371_000.0) -> float:
    """Visión directa máxima entre h1 y h2: √(2kRh1) + √(2kRh2)."""
    return math.sqrt(2 * k * r_m * h1_m) + math.sqrt(2 * k * r_m * h2_m)


def altura_minima_mastiles(d_m, f_hz, despeje=0.6, k=4 / 3) -> float:
    """Mástiles iguales que despejan el 60 % de la primera zona de
    Fresnel en el centro, más el abultamiento de la Tierra."""
    r = radio_fresnel(d_m / 2, d_m / 2, f_hz)
    return despeje * r + abultamiento_tierra(d_m / 2, d_m / 2, k)


def espera_ciclo_trabajo(toa_s: float, ciclo: float) -> float:
    """Silencio mínimo tras emitir toa_s con un ciclo (0,01 = 1 %)."""
    return toa_s * (1 / ciclo - 1)


def mensajes_por_hora(toa_s: float, ciclo: float) -> int:
    """Emisiones de toa_s que caben en una hora con ese ciclo."""
    return int(3600 * ciclo // toa_s)
