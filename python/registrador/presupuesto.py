"""Presupuesto del registrador 76: energía del nodo y uso de la radio.

Reutiliza el modelo de ciclo del capítulo 73 (estacion.presupuesto) y
el tiempo en el aire de ESP-NOW del capítulo 44 (espnow.trama). Todas
las hipótesis son argumentos con su valor por omisión aquí, para que
se vean; las fuentes de cada número están en calculos/cap77.py.
"""
from __future__ import annotations

from dataclasses import dataclass

from espnow.trama import tiempo_en_aire_us
from estacion.presupuesto import Ciclo, Fase, autonomia_h

# Capa física de 802.11b a 1 Mbit/s (capítulo 44): µs
DIFS, BACKOFF, SIFS = 50.0, 310.0, 10.0
T_ACK = 192.0 + 14 * 8


@dataclass(frozen=True)
class Hipotesis:
    """Corrientes (mA o µA) y tiempos (s) del nodo; ver cap77.py."""
    i_cpu_ma: float = 23.0        # C3 a 160 MHz, radio apagada
    i_rx_ma: float = 84.0         # radio encendida escuchando
    i_tx_ma: float = 335.0        # transmisión a 21 dBm
    i_acel_ma: float = 0.28       # ICM-42688-P, solo acelerómetro LN
    t_arranque_s: float = 0.040   # despertar e iniciar el sensor
    t_muestreo_s: float = 1.024   # 4 ventanas de 256 ms a 1 kHz
    t_analisis_s: float = 0.012   # 4 × (FFT + red), supuesto
    t_espera_ack_s: float = 0.030  # radio encendida hasta el ACK
    ua_sueno_chip: float = 5.0    # deep sleep del C3
    ua_regulador: float = 5.0     # regulador de bajo consumo
    ua_sensor_dormido: float = 7.5   # ICM-42688-P en sleep
    ua_divisor: float = 3.7 / 2.0    # 3,7 V entre 2 MΩ


H = Hipotesis()


def fases_medida(h: Hipotesis = H) -> list[Fase]:
    """Lo que se gasta en cada despertar, se envíe o no."""
    return [
        Fase("arranque", h.t_arranque_s, h.i_cpu_ma),
        Fase("muestreo", h.t_muestreo_s, h.i_cpu_ma + h.i_acel_ma),
        Fase("análisis", h.t_analisis_s, h.i_cpu_ma),
    ]


def carga_envio_mas(n_bytes: int, h: Hipotesis = H) -> float:
    """mA·s de más de un despertar que envía n_bytes por ESP-NOW:
    la radio escucha mientras espera el ACK y transmite la trama."""
    t_tx = tiempo_en_aire_us(n_bytes) / 1e6
    return h.t_espera_ack_s * h.i_rx_ma + t_tx * h.i_tx_ma


def ciclo_base(periodo_s: float, h: Hipotesis = H) -> Ciclo:
    return Ciclo(periodo_s, fases_medida(h),
                 continuas_ua={"divisor": h.ua_divisor},
                 sueno_ua={"chip": h.ua_sueno_chip,
                           "regulador": h.ua_regulador,
                           "sensor": h.ua_sensor_dormido})


def corriente_media_ma(periodo_s: float, envios_dia: float,
                       n_bytes: int = 20, h: Hipotesis = H) -> float:
    """Corriente media: el ciclo de medida más los envíos del día."""
    base = ciclo_base(periodo_s, h).corriente_media_ma()
    return base + envios_dia * carga_envio_mas(n_bytes, h) / 86400


def envios_dia_eventos(periodo_s: float, latido_ciclos: int,
                       anomalias_dia: float) -> float:
    """Latidos (si no hay otro envío en ese tiempo) y dos mensajes
    (anomalía y vuelta a la normal) por cada anomalía."""
    return 86400 / (periodo_s * latido_ciclos) + 2 * anomalias_dia


# ------------------------------------------------ tres formas de enviar
@dataclass
class Estrategia:
    nombre: str
    bytes_dia: float
    tramas_dia: float
    aire_s_dia: float            # tiempo de canal ocupado
    i_media_ma: float
    autonomia_dias: float


def ciclo_canal_us(n_bytes: int) -> float:
    """Canal ocupado por una trama con su ACK (DIFS, espera media,
    trama, SIFS y ACK)."""
    return DIFS + BACKOFF + tiempo_en_aire_us(n_bytes) + SIFS + T_ACK


def estrategias(capacidad_mah: float = 1000.0, util: float = 0.8,
                periodo_s: float = 60.0, latido: int = 60,
                anomalias_dia: float = 2.0, fs_hz: float = 1000.0,
                bytes_muestra: int = 2, h: Hipotesis = H
                ) -> list[Estrategia]:
    """Datos en bruto, bandas de cada ventana y solo eventos."""
    res = []
    # 1. En bruto: la radio no puede dormir (llegan 2000 B cada s);
    #    tramas llenas de 250 B; el chip escucha todo el tiempo.
    b_dia = fs_hz * bytes_muestra * 86400
    tramas = b_dia / 250
    aire = tramas * ciclo_canal_us(250) / 1e6
    i = (h.i_rx_ma + h.i_acel_ma
         + tramas * tiempo_en_aire_us(250) / 1e6
         * (h.i_tx_ma - h.i_rx_ma) / 86400)
    res.append(Estrategia("en bruto", b_dia, tramas, aire, i,
                          capacidad_mah * util / i / 24))
    # 2. Bandas: 4 ventanas × 32 bandas × 1 B en cada despertar.
    n = 4 * 32
    tramas = 86400 / periodo_s
    i = corriente_media_ma(periodo_s, tramas, n, h)
    res.append(Estrategia("bandas", tramas * n, tramas,
                          tramas * ciclo_canal_us(n) / 1e6, i,
                          capacidad_mah * util / i / 24))
    # 3. Solo eventos de 20 B.
    tramas = envios_dia_eventos(periodo_s, latido, anomalias_dia)
    i = corriente_media_ma(periodo_s, tramas, 20, h)
    res.append(Estrategia("eventos", tramas * 20, tramas,
                          tramas * ciclo_canal_us(20) / 1e6, i,
                          capacidad_mah * util / i / 24))
    return res


def autonomia_dias(periodo_s: float, envios_dia: float,
                   capacidad_mah: float = 1000.0, util: float = 0.8,
                   autodescarga_mes: float = 0.0,
                   h: Hipotesis = H) -> float:
    i = corriente_media_ma(periodo_s, envios_dia, 20, h)
    return autonomia_h(i, capacidad_mah, util, autodescarga_mes) / 24
