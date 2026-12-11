"""Energía y autonomía del nodo rastreador 78a (capítulo 78).

Cada despertar es una sucesión de fases (corriente, duración). La carga de un
despertar es Q = Σ Iₖ·tₖ; entre despertares el nodo duerme con la corriente
de reposo de todo lo que queda alimentado. La corriente media de un día es

    Ī = (N_desp·Q_desp + N_env·Q_env + I_reposo·t_dormido) / 86 400 s

y la autonomía, la capacidad útil de la batería entre Ī.

Las cifras con hoja de datos llevan su fuente en el comentario; las demás son
SUPUESTOS del libro, a medir en placa con el INA219 (capítulo 23).
"""
from __future__ import annotations

from dataclasses import dataclass, field

DIA = 86_400.0


@dataclass(frozen=True)
class Consumos:
    i_cpu: float = 0.030          # A: ESP32-S3 despierto, sin radio WiFi/BLE (supuesto)
    t_arranque: float = 0.25      # s: arranque desde deep sleep y lectura (supuesto)
    i_gps_adq: float = 0.032      # A: NEO-M8N en adquisición, GPS+GLONASS (hoja, tabla 11)
    t_fix: float = 3.0            # s: fijo en caliente con margen (hoja: TTFF caliente 1 s)
    i_tx: float = 0.045           # A: SX1262 a +14 dBm, ajuste óptimo (hoja, tabla 3-6)
    i_rx: float = 0.0046          # A: SX1262 recibiendo LoRa 125 kHz con DC-DC (tabla 3-5)
    t_rx: float = 0.10            # s: dos ventanas de recepción abiertas, en total (supuesto)
    t_espera_rx: float = 2.0      # s: el ESP32 espera RX1 y RX2 (LoRaWAN clase A)
    i_chip_dormido: float = 7e-6  # A: ESP32-S3 en deep sleep (variantes.json)
    i_radio_dormida: float = 0.6e-6   # A: SX1262 en sleep con arranque templado (tabla 3-5)
    i_gps_reserva: float = 30e-6  # A: NEO-M8N en reserva por software, VCC = 3 V (hoja)
    i_regulador: float = 5e-6     # A: regulador LDO de bajo consumo en reposo (supuesto)
    i_divisor: float = 4.2 / 2e6  # A: divisor de 1 MΩ + 1 MΩ con la batería a 4,2 V


@dataclass(frozen=True)
class Perfil:
    """Cómo pasa el día el rastreador (supuesto del libro)."""
    horas_mov: float = 2.0
    t_desp_mov: float = 60.0      # s entre despertares en movimiento
    t_env_mov: float = 60.0       # s entre envíos en movimiento
    t_desp_parado: float = 300.0
    t_env_parado: float = 900.0
    lorawan: bool = True          # False: LoRa punto a punto, sin ventanas de bajada


def reposo(c: Consumos) -> float:
    return c.i_chip_dormido + c.i_radio_dormida + c.i_gps_reserva + c.i_regulador + c.i_divisor


def carga_despertar(c: Consumos) -> float:
    """A·s de un despertar sin envío: arranque y posición."""
    return c.i_cpu * c.t_arranque + (c.i_cpu + c.i_gps_adq) * c.t_fix


def carga_envio(c: Consumos, toa_s: float, lorawan: bool = True) -> float:
    """A·s que añade un envío: emisión y, en LoRaWAN, la espera de las dos ventanas."""
    q = (c.i_cpu + c.i_tx) * toa_s
    if lorawan:
        q += c.i_cpu * c.t_espera_rx + c.i_rx * c.t_rx
    return q


def corriente_media(c: Consumos, p: Perfil, toa_s: float) -> dict:
    t_mov = p.horas_mov * 3600
    t_par = DIA - t_mov
    n_desp = t_mov / p.t_desp_mov + t_par / p.t_desp_parado
    n_env = t_mov / p.t_env_mov + t_par / p.t_env_parado
    q_d, q_e = carga_despertar(c), carga_envio(c, toa_s, p.lorawan)
    t_despierto = n_desp * (c.t_arranque + c.t_fix) + n_env * (
        toa_s + (c.t_espera_rx if p.lorawan else 0))
    q_rep = reposo(c) * (DIA - t_despierto)
    total = n_desp * q_d + n_env * q_e + q_rep
    return {"media": total / DIA, "despertares": n_desp, "envios": n_env,
            "frac_despertar": n_desp * q_d / total, "frac_envio": n_env * q_e / total,
            "frac_reposo": q_rep / total, "t_despierto": t_despierto}


def autonomia_dias(capacidad_mah: float, i_media: float, util: float = 0.8) -> float:
    return capacidad_mah * 1e-3 * util / i_media / 24
