"""Capítulo 13 (1-Wire): tiempos de ranura, duración de las
operaciones, pull-up, alimentación parásita y búsqueda de ROM.

Imprime un único JSON {clave: texto ya formateado} para el maquetador.
Fuentes de los datos (no son cálculos):
  - tiempos A-J: Maxim AN126, «1-Wire Communication Through
    Software», tabla 2, velocidad estándar;
  - DS18B20 (hoja de datos de Maxim/Analog Devices): VIH = 2,2 V con
    alimentación propia, IL = 4 mA con VI/O = 0,4 V, CIN/OUT = 25 pF,
    IDD activa máx. = 1,5 mA, VPU parásita mínima = 3,0 V,
    tCONV = 93,75 / 187,5 / 375 / 750 ms para 9 / 10 / 11 / 12 bits.
Hipótesis (no son medidas):
  - VDD = 3,3 V y pull-up de 4,7 kΩ;
  - un cable de par trenzado tiene unos 50 pF/m (supuesto: mira la
    hoja de datos de tu cable);
  - en una lectura, quien decide si la línea es un 1 es el maestro:
    se usa el VIH del ESP32, 0,75·VDD (ESP32 Series Datasheet v5.3,
    tabla 5-3 «DC Characteristics»), más exigente que los 2,2 V del
    DS18B20.
"""
import json
import math

A, B, C, D, E, F, G, H, I, J = 6, 64, 60, 10, 9, 55, 0, 480, 70, 410
VDD, VOL, IOL = 3.3, 0.4, 4e-3
VIH_DS = 2.2
VIH = 0.75 * VDD   # ESP32, hoja de datos v5.3, tabla 5-3
RP = 4700.0
C_PIN = 25e-12
C_METRO = 50e-12
I_CONV = 1.5e-3
VPU_MIN = 3.0
T_CONV = {9: 93.75, 10: 187.5, 11: 375.0, 12: 750.0}


def num(x, dec=1):
    return f"{x:.{dec}f}".replace(".", ",")


def miles(x):
    return f"{x:,.0f}".replace(",", " ")


r = {}
# --- ranuras y reinicio
slot1, slot0, slotr = A + B, C + D, A + E + F
reset = G + H + I + J
r["slot1"] = f"{slot1} µs"
r["slot0"] = f"{slot0} µs"
r["slotr"] = f"{slotr} µs"
r["muestreo"] = f"{A + E} µs"
r["reset"] = f"{reset} µs"
r["kbit"] = f"≈ {num(1e3 / slot1, 1)} kbit/s"
r["byte_us"] = f"{8 * slot1} µs"

# --- operaciones completas (tiempo de bus, sin la CPU)


def t_bytes(n):
    return n * 8 * slot1


t_conv_cmd = reset + t_bytes(2)                  # CC 44
t_leer_uno = reset + t_bytes(2 + 9)              # CC BE + 9 bytes
t_match = reset + t_bytes(1 + 8 + 1 + 9)         # 55 ROM BE + 9
r["t_cc44"] = f"{num(t_conv_cmd / 1000, 2)} ms"
r["t_leer_skip"] = f"{num(t_leer_uno / 1000, 2)} ms"
r["t_leer_match"] = f"{num(t_match / 1000, 2)} ms"
r["t_ciclo_1"] = f"≈ {num((t_conv_cmd + t_leer_uno) / 1000 + 750, 0)} ms"
pasada = reset + t_bytes(1) + 64 * 3 * slot1
r["t_pasada"] = f"{num(pasada / 1000, 2)} ms"
for n in (1, 4, 8, 20):
    r[f"t_busqueda_{n}"] = f"≈ {num(n * pasada / 1000, 0)} ms"
    ciclo = t_conv_cmd + 750e3 + n * t_match
    r[f"t_ciclo_match_{n}"] = f"≈ {num(ciclo / 1000, 0)} ms"
    r[f"bus_lectura_{n}"] = f"≈ {num(n * t_match / 1000, 1)} ms"
r["bits_pasada"] = f"{8 + 64 * 3}"

# --- pull-up: tiempo de subida hasta VIH y longitud de cable
k = -math.log(1 - VIH / VDD)                     # t = k·R·C
r["k_vih"] = num(k, 2)
r["vih"] = f"{num(VIH, 3)} V"
r["k_vih_ds"] = num(-math.log(1 - VIH_DS / VDD), 2)
c_max = E * 1e-6 / (k * RP)
r["c_max"] = f"≈ {miles(c_max * 1e12)} pF"
for n_sens in (1, 10):
    metros = (c_max - n_sens * C_PIN) / C_METRO
    r[f"l_max_{n_sens}"] = f"≈ {num(metros, 0)} m"
for metros in (1, 10, 30):
    cb = metros * C_METRO + 2 * C_PIN
    r[f"tsub_{metros}m"] = f"≈ {num(k * RP * cb * 1e6, 1)} µs"
r["rp_min"] = f"≈ {num((VDD - VOL) / IOL, 0)} Ω"
r["i_bajada"] = f"≈ {num((VDD - VOL) / RP * 1e3, 2)} mA"

# --- alimentación parásita
r["caida_4k7"] = f"≈ {num(I_CONV * RP, 2)} V"
r["r_fuerte_max"] = f"{num((VDD - VPU_MIN) / I_CONV, 0)} Ω"
for n in (1, 4, 8):
    r[f"i_fuerte_{n}"] = f"{num(n * I_CONV * 1e3, 1)} mA"
r["v_margen"] = f"{num((VDD - VPU_MIN) * 1000, 0)} mV"

# --- resolución y tiempos de conversión
for bits, t in T_CONV.items():
    r[f"res_{bits}"] = f"{num(2.0 ** -(bits - 8), 4)} °C"
    r[f"tconv_{bits}"] = f"{num(t, 2 if t < 100 else 1)} ms"
r["ruido_crc"] = f"≈ {num(100 / 256, 2)} %"
r["roms_posibles"] = "2⁴⁸ ≈ 2,8·10¹⁴"

# --- ejercicios
r["e3_bits"] = f"{8 * 11}"
r["e3_ms"] = f"{num((reset + t_bytes(11)) / 1000, 2)} ms"
r["e7_c"] = f"≈ {miles((15 * C_METRO + 6 * C_PIN) * 1e12)} pF"
r["e7_t"] = f"≈ {num(k * RP * (15 * C_METRO + 6 * C_PIN) * 1e6, 1)} µs"
r["e7_r"] = (f"≈ {miles(E * 1e-6 / (k * (15 * C_METRO + 6 * C_PIN)))}"
             " Ω")
_c7 = 15 * C_METRO + 6 * C_PIN
_r80 = 0.8 * E * 1e-6 / (k * _c7)
r["e7_r80"] = f"≈ {num(_r80 / 1e3, 1)} kΩ"
_e12 = [1.0, 1.2, 1.5, 1.8, 2.2, 2.7, 3.3, 3.9, 4.7, 5.6, 6.8, 8.2]
r["e7_e12"] = f"{num(max(v for v in _e12 if v * 1e3 <= _r80), 1)} kΩ"
r["e7_margen"] = f"≈ {num(100 * (1 - k * RP * _c7 / (E * 1e-6)), 0)} %"
e8 = 6 * 1.5e-3
r["e8_i"] = f"{num(e8 * 1e3, 1)} mA"
r["e8_v"] = f"≈ {num(VDD - e8 * 20, 2)} V"
r["e10_ciclo"] = f"≈ {num((t_conv_cmd + 750e3 + 12 * t_match) / 1e3, 0)} ms"
r["e10_bus"] = f"≈ {num(12 * t_match / 1e3, 1)} ms"
r["e10_conv_9"] = f"≈ {num((t_conv_cmd + 93.75e3 + 12 * t_match) / 1e3, 0)} ms"

print(json.dumps(r, ensure_ascii=False))
