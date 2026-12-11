"""Presupuesto de CPU y de potencia del robot autónomo (capítulo 75).

CPU. Cada núcleo ejecuta tareas periódicas con prioridad fija y expulsión
(FreeRTOS). Con periodo Tᵢ y tiempo de cálculo en el peor caso Cᵢ:

  utilización          U = Σ Cᵢ/Tᵢ   (necesario: U ≤ 1)
  cota de Liu y Layland n·(2^(1/n) − 1) (suficiente con prioridades
                        monótonas en la frecuencia y plazo = periodo)
  tiempo de respuesta  Rᵢ = Cᵢ + Σ_{j más prioritaria} ⌈Rᵢ/Tⱼ⌉·Cⱼ
                        (análisis exacto de Joseph y Pandya, 1986; se
                        itera desde Rᵢ = Cᵢ hasta que no cambia o pasa de Tᵢ)

Potencia. Cada consumidor cuelga de un raíl (batería o regulador de 5 V)
con su corriente media; el regulador conmutado pasa la potencia a la
batería con un rendimiento η. La autonomía es la energía útil de la
batería dividida entre la potencia media.
"""
from __future__ import annotations

import math
from dataclasses import dataclass


@dataclass(frozen=True)
class Tarea:
    nombre: str
    nucleo: int
    periodo_ms: float
    c_ms: float            # peor tiempo de cálculo (hipótesis hasta medirlo)
    prioridad: int         # FreeRTOS: número mayor = más prioritaria


def utilizacion(tareas, nucleo: int) -> float:
    return sum(t.c_ms / t.periodo_ms for t in tareas if t.nucleo == nucleo)


def cota_liu_layland(n: int) -> float:
    """n·(2^(1/n) − 1): 1 con una tarea y tiende a ln 2 ≈ 0,693 con muchas."""
    return n * (2 ** (1 / n) - 1) if n else 1.0


def tiempo_respuesta(tareas, nucleo: int) -> dict[str, float]:
    """Peor tiempo de respuesta de cada tarea del núcleo (inf si no cabe en su periodo)."""
    del_nucleo = [t for t in tareas if t.nucleo == nucleo]
    res = {}
    for t in del_nucleo:
        superiores = [o for o in del_nucleo if o.prioridad > t.prioridad]
        r = t.c_ms
        while True:
            nuevo = t.c_ms + sum(math.ceil(r / o.periodo_ms - 1e-12) * o.c_ms for o in superiores)
            if nuevo > t.periodo_ms:
                r = math.inf
                break
            if abs(nuevo - r) < 1e-12:
                break
            r = nuevo
        res[t.nombre] = r
    return res


@dataclass(frozen=True)
class Consumidor:
    nombre: str
    rail: str              # "bateria" o "5V"
    corriente_a: float     # media, en amperios
    fuente: str            # hoja de datos o «supuesto»


def potencia_media(consumidores, v_bateria: float, v_5: float = 5.0, rendimiento: float = 0.85) -> dict:
    """Potencia de cada raíl y total vista desde la batería (W)."""
    p_bat = sum(c.corriente_a * v_bateria for c in consumidores if c.rail == "bateria")
    p_5 = sum(c.corriente_a * v_5 for c in consumidores if c.rail == "5V")
    total = p_bat + p_5 / rendimiento
    return {"bateria": p_bat, "5V": p_5, "total": total, "corriente": total / v_bateria}


def autonomia_h(capacidad_ah: float, v_bateria: float, potencia_w: float, util: float = 0.8) -> float:
    """Horas con una fracción ``util`` de la energía nominal C·V."""
    return capacidad_ah * v_bateria * util / potencia_w


# Tareas del proyecto 75a en el ESP32-S3. Periodos y prioridades: los del
# firmware. Tiempos de cálculo: HIPÓTESIS del libro hasta medirlos con los
# contadores que publica la telemetría («cpu» en el JSON de MQTT).
TAREAS_75A = (
    Tarea("control", 1, 5.0, 0.6, 23),        # encoders, PI, odometría, IMU
    Tarea("vision", 1, 40.0, 12.0, 5),        # Otsu y bandas en 160 × 120
    Tarea("radio", 0, 10.0, 1.0, 23),         # WiFi y BLE (pilas de Espressif)
    Tarea("comportamiento", 0, 20.0, 0.2, 10),
    Tarea("sensores", 0, 33.0, 1.5, 8),       # ToF, radar e INA219
    Tarea("telemetria", 0, 100.0, 3.0, 3),    # BLE a 10 Hz; JSON y MQTT a 2 Hz
)

# Consumo medio del robot avanzando a 0,25 m/s. Las cifras con hoja de
# datos llevan su fuente; las demás son supuestos a medir con el INA219.
CONSUMO_75A = (
    Consumidor("motores (dos, en marcha)", "bateria", 0.30, "supuesto"),
    Consumidor("XIAO ESP32S3 Sense con cámara, WiFi y BLE", "5V", 0.25, "supuesto"),
    Consumidor("HLK-LD2450", "5V", 0.120, "manual de Hi-Link, tabla de parámetros"),
    Consumidor("VL53L0X midiendo", "5V", 0.019, "hoja de datos de ST, consumo"),
    Consumidor("MPU-6050", "5V", 0.0038, "hoja de datos, «Normal Operating Current»"),
    Consumidor("INA219 y TB6612FNG (lógica)", "5V", 0.003, "supuesto"),
)
