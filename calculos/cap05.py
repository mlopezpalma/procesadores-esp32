"""Capítulo 5 — números calculados: resolución del LEDC, servo y MCPWM.

Fuentes de los datos del chip (ESP-IDF 5.5 del núcleo Arduino-ESP32 3.3.13):
- SOC_LEDC_TIMER_BIT_WIDTH en soc_caps.h: 20 bits (ESP32, C6, H2) y 14 bits (S2, S3, C3).
- Reloj del LEDC con ledcAttach(): esp32-hal-ledc.c usa LEDC_USE_XTAL_CLK si el chip lo admite
  (S2, S3, C3, C6, H2) y LEDC_AUTO_CLK en el ESP32 (APB = 80 MHz, APB_CLK_FREQ en soc.h).
  XTAL = 40 MHz (S2, S3, C3, C6) y 32 MHz (H2), según soc_caps.h/soc.h.
- Divisor del temporizador LEDC: campo de 18 bits con 8 de fracción (ledc_struct.h, LEDC_LL_FRACTIONAL_BITS = 8),
  así que va de 1 a ≈ 1024.
Imprime un único JSON {clave: texto ya formateado}.
"""
import json
import math


def es(x, dec=1):
    return f"{x:.{dec}f}".replace(".", ",")


def miles(n):
    return f"{n:,.0f}".replace(",", " ")


RELOJES = {"80 MHz (ESP32, APB)": 80e6, "40 MHz (S2, S3, C3, C6, XTAL)": 40e6, "32 MHz (H2, XTAL)": 32e6}
TOPE = {80e6: 20, 40e6: 14, 32e6: 20}   # con 40 MHz el tope es 14 en S2/S3/C3 (20 en C6)


def bits_max(f_reloj, f_pwm, tope):
    """Mayor n con f_reloj / (f_pwm · 2^n) >= 1, limitado por el ancho del contador."""
    return min(tope, math.floor(math.log2(f_reloj / f_pwm)))


r = {}
# Tabla del capítulo: las ocho frecuencias del programa 05a y los cuatro casos de reloj/tope.
CASOS = (("esp32", 80e6, 20), ("c6", 40e6, 20), ("s3", 40e6, 14), ("h2", 32e6, 20))
for f in (50, 1000, 5000, 20000, 40000, 100000, 312500, 1000000):
    for et, clk, tope in CASOS:
        r[f"bits_{f}_{et}"] = str(bits_max(clk, f, tope))
# Cuentas por periodo a 5 kHz
r["cuentas_5k_80"] = miles(80e6 / 5e3)
r["cuentas_5k_40"] = miles(40e6 / 5e3)
r["log2_8000"] = f"≈ {es(math.log2(8000), 2)}"
# Frecuencia mínima con 8 bits y XTAL de 40 MHz: divisor máximo ≈ 1024.
fmin_8_40 = 40e6 / (1024 * 2**8)
r["fmin_8bits_40"] = f"≈ {es(fmin_8_40, 0)} Hz"
fmin_14_40 = 40e6 / (1024 * 2**14)
r["fmin_14bits_40"] = f"≈ {es(fmin_14_40, 1)} Hz"
# Resolución del ciclo de trabajo
r["paso_8bits"] = f"≈ {es(100 / 256, 2)} %"
r["paso_12bits"] = f"≈ {es(100 / 4096, 3)} %"

# --- Servo: 50 Hz, 14 bits ----------------------------------------------
T = 20e-3
N = 2**14
r["servo_niveles"] = miles(N)
r["servo_tick"] = f"≈ {es(T / N * 1e6, 2)} µs"
for us in (1000, 1500, 2000):
    r[f"servo_cuentas_{us}"] = es(us * 1e-6 / T * N, 1)
    r[f"servo_cuentas_{us}_ent"] = str(int(us * 1e-6 / T * N))
cuentas_rango = (2000 - 1000) * 1e-6 / T * N
r["servo_cuentas_rango"] = f"≈ {es(cuentas_rango, 0)}"
r["servo_grados_cuenta"] = f"≈ {es(180 / cuentas_rango, 2)}°"
r["servo_div_40"] = f"≈ {es(40e6 / (50 * N), 1)}"
r["servo_div_32"] = f"≈ {es(32e6 / (50 * N), 1)}"
# Servo con 8 bits: ¿cuántas cuentas entre 1 y 2 ms?
r["servo_cuentas_rango_8bits"] = f"≈ {es((1e-3) / T * 256, 1)}"

# --- MCPWM ---------------------------------------------------------------
res = 8e6          # 160 MHz / 20 y 96 MHz / 12: divide exacto en ESP32, S3, C6 y H2
periodo_ticks = 400
dt_ticks = 8
r["mcpwm_tick"] = f"{es(1e9 / res, 0)} ns"
r["mcpwm_div_160"] = es(160e6 / res, 0)
r["mcpwm_div_96"] = es(96e6 / res, 0)
r["mcpwm_div_96_10"] = es(96e6 / 10e6, 1)
r["mcpwm_frec"] = f"{es(res / periodo_ticks / 1e3, 0)} kHz"
r["mcpwm_periodo"] = f"{es(periodo_ticks / res * 1e6, 0)} µs"
r["mcpwm_paso_ciclo"] = f"{es(100 / periodo_ticks, 2)} %"
r["mcpwm_tm"] = f"{es(dt_ticks / res * 1e6, 0)} µs"
r["mcpwm_tm_fraccion"] = f"{es(2 * dt_ticks / periodo_ticks * 100, 0)} %"
# Error de tensión media por tiempo muerto en un puente con carga inductiva (hipótesis: Vbus = 12 V)
r["mcpwm_err_v_12"] = f"≈ {es(12 * 2 * dt_ticks / periodo_ticks, 2)} V"
# Energía perdida en cortocircuito si no hubiera tiempo muerto: no se calcula (depende del MOSFET).

# --- LED ----------------------------------------------------------------
# Hipótesis: LED rojo con caída directa de 2,0 V, resistencia de 330 Ω, salida a 3,3 V.
i_led = (3.3 - 2.0) / 330
r["i_led"] = f"≈ {es(i_led * 1e3, 1)} mA"
r["i_led_media_25"] = f"≈ {es(i_led * 0.25 * 1e3, 1)} mA"
# Gamma 2,2: ciclo de trabajo para el 50 % de brillo percibido y primer paso no nulo con 8 y 12 bits
r["gamma_50"] = f"≈ {es(0.5 ** 2.2 * 100, 1)} %"
r["gamma_5pc_8bits"] = f"{round(0.05 ** 2.2 * 255)}"
r["gamma_5pc_12bits"] = f"{round(0.05 ** 2.2 * 4095)}"
r["gamma_10pc_8bits"] = f"{round(0.1 ** 2.2 * 255)}"
r["gamma_10pc_12bits"] = f"{round(0.1 ** 2.2 * 4095)}"

# --- Números de las soluciones --------------------------------------------
for d in (10, 50, 90):
    r[f"vmedia_{d}"] = f"{es(3.3 * d / 100, 2)} V"
r["i_led_media_50"] = f"≈ {es(i_led * 0.5 * 1e3, 2)} mA"
r["bits_25k_40"] = str(bits_max(40e6, 25e3, 14))
r["bits_25k_80"] = str(bits_max(80e6, 25e3, 20))
r["cuentas_25k_40"] = miles(40e6 / 25e3)
r["cuentas_25k_80"] = miles(80e6 / 25e3)
r["gamma_25"] = f"≈ {es(0.25 ** 2.2 * 100, 1)} %"
rango = (2500 - 500) * 1e-6 / T * N
r["servo2_cuentas"] = f"≈ {es(rango, 0)}"
r["servo2_grados"] = f"≈ {es(180 / rango, 3)}°"
# Ejercicio 9: tiempo muerto con margen del 50 % sobre 250 + 150 ns, en ticks de 125 ns
tm_ns = (250 + 150) * 1.5
ticks = math.ceil(tm_ns / 125)
r["e9_tm_ns"] = f"{es(tm_ns, 0)} ns"
r["e9_ticks"] = str(ticks)
r["e9_tm_real"] = f"{es(ticks * 125, 0)} ns"
r["e9_fraccion"] = f"{es(2 * ticks * 125e-9 / 50e-6 * 100, 1)} %"
# Ejercicio 11: zumbador a 440 Hz con reloj de 40 MHz
r["bits_440_40"] = str(bits_max(40e6, 440, 14))
r["log2_440"] = f"≈ {es(math.log2(40e6 / 440), 1)}"

print(json.dumps(r, ensure_ascii=False))
