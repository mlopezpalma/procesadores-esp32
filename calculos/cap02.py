"""Capítulo 2 — VS Code y PlatformIO: números calculados.

Imprime un único JSON {clave: texto ya formateado} que el maquetador
sustituye como {=cap02.clave}.

Hipótesis y fuentes:
- Trama UART 8N1: 1 bit de inicio + 8 de datos + 1 de parada = 10 bit.
- upload_speed = 460800 baudios: manifiesto de las seis placas en la
  plataforma pioarduino 55.03.313 (boards/*.json, "upload.speed").
- Reloj de LEDC de 80 MHz en el ESP32 (APB; LEDC_AUTO_CLK en esp32-hal-ledc.c
  y tabla 7.2-4 del manual técnico v5.9).
"""
import json
import math


def num(x, dec=2):
    return f"{x:.{dec}f}".replace(".", ",")


def ap(x, dec=2):
    signo = "" if math.isclose(round(x, dec), x, rel_tol=1e-12) else "≈ "
    return signo + num(x, dec)


def miles(x):
    return f"{int(round(x)):,}".replace(",", " ")


R = {}
BITS_TRAMA = 10
# Monitor serie a 115 200 baudios
b = 115200
R["t_byte_115200"] = f"{ap(BITS_TRAMA / b * 1e6, 1)} µs"
R["bps_115200"] = f"{miles(b / BITS_TRAMA)} bytes/s"
linea = 60  # caracteres de una línea típica del programa 01a
R["t_linea_60"] = f"{ap(linea * BITS_TRAMA / b * 1e3, 1)} ms"
# Mismo texto a 9600 baudios (ejercicio)
R["t_linea_60_9600"] = f"{ap(linea * BITS_TRAMA / 9600 * 1e3, 1)} ms"
# Subida de 1 MiB sin compresión a 460 800 baudios
up = 460800
R["subida_1mib"] = f"{ap(2**20 * BITS_TRAMA / up, 1)} s"
R["subida_1mib_115200"] = f"{ap(2**20 * BITS_TRAMA / b, 1)} s"
# Temporizador a 1 MHz: tic, alarma y desbordamiento del contador
R["tic_1mhz"] = "1 µs"
R["alarma_500000"] = num(500000 / 1e6, 1) + " s"
R["desborde_64"] = f"{ap(2**64 / 1e6 / 3.15576e7 / 1e3, 0)} mil años"
R["desborde_64_80"] = f"≈ {miles(2**64 / 80e6 / 3.15576e7)} años"
# Contador de 54 bit del S3, C3, C6 y H2 (SOC_TIMER_GROUP_COUNTER_BIT_WIDTH
# en soc_caps.h de ESP-IDF 5.5.6)
R["desborde_54_1mhz"] = f"≈ {miles(2**54 / 1e6 / 3.15576e7)} años"
R["desborde_54_80"] = f"{ap(2**54 / 80e6 / 3.15576e7, 1)} años"
# LEDC: 5 kHz con 10 y 12 bit
f_pwm = 5000
for bits in (10, 12):
    R[f"pasos_{bits}"] = miles(2**bits)
    R[f"reloj_{bits}"] = f"{ap(f_pwm * 2**bits / 1e6, 2)} MHz"
R["periodo_5k"] = f"{num(1e6 / f_pwm, 0)} µs"
R["paso_10"] = f"{ap(1e6 / f_pwm / 2**10, 3)} µs"
R["bits_max_5k"] = str(math.floor(math.log2(80e6 / f_pwm)))
R["bits_max_20k"] = str(math.floor(math.log2(80e6 / 20000)))
# Rampa del LED del 02a: 1000 ms de subida, 1023 pasos, loop cada 5 ms
R["actualizaciones"] = str(1000 // 5)
R["salto_duty"] = ap(1023 / (1000 / 5), 1)
# ADC de 12 bit y escala de 3300 mV del 02b
R["mv_por_paso"] = f"{ap(3300 / 4095, 2)} mV"
R["duty_1650"] = miles(1650 * 4095 // 3300)
print(json.dumps(R, ensure_ascii=False))
