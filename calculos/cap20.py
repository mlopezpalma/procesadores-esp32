"""Capítulo 20 — Sensores ambientales: números del capítulo y de los ejercicios.

Imprime un único JSON {clave: texto ya formateado} que el capítulo cita
con {=cap20.clave}.

Fuentes de los datos de entrada (hojas de datos citadas en el capítulo):
- DHT22/AM2302 (Aosong): trama de 40 bits, HR y T en décimas, suma de
  control = 8 bits bajos de la suma de los 4 primeros bytes; bit alto de
  T = signo.
- DS18B20 (Analog Devices): 12 bits = 0,0625 °C y 750 ms; cada bit
  menos divide por 2 el tiempo de conversión.
- BME280 (Bosch BST-BME280-DS001 rev. 1.24): presión relativa ±0,12 hPa,
  absoluta ±1,0 hPa; HR τ63 = 1 s.
- SHT3x-DIS (Sensirion, v7): HR τ63 = 8 s. AHT20 (Aosong V1.1): HR τ63 = 8 s.
- SCD4x (Sensirion, v1.7): SCD40 ±(50 ppm + 5 %), τ63 = 60 s,
  15 mA a 3,3 V en medida periódica.
- PMS5003 (Plantower V2.3): trama de 32 bytes a 9600 baudios 8N1; ≤ 100 mA
  activo y ≤ 200 µA en reposo a 5 V; ≥ 30 s tras despertar.
- BH1750FVI (ROHM rev. D): lx = cuentas / 1,2 en modo H.
- VEML7700 (Vishay 84286 rev. 1.8 y nota 84323): 0,0042 lx/cuenta con
  ganancia ×2 y 800 ms; polinomio de corrección a·x⁴ + b·x³ + c·x² + d·x.
- MQ-135 (Hanwei): calefactor 5 V y 33 Ω; Rs = RL·(Vc − Vout)/Vout.
Hipótesis propias (se dicen en el texto):
- Magnus con a = 17,62 y b = 243,12 °C (Sensirion, −45…60 °C).
- Atmósfera estándar: h = 44330·(1 − (p/p0)^(1/5,255)), p0 = 1013,25 hPa.
- Respuesta de primer orden: y(t) = 1 − exp(−t/τ).
- Un sensor NDIR mide moléculas por volumen: sin compensar, la lectura
  escala con p/p0.
"""
import json
import math


def coma(x, dec=1):
    return f"{x:.{dec}f}".replace(".", ",").replace("-", "−")


def miles(x):
    return f"{x:,.0f}".replace(",", " ")


out = {}

# ---------- DHT22: trama de ejemplo (HR = 65,2 %, T = 35,1 °C) ----------
hr10, t10 = 652, 351
b = [hr10 >> 8, hr10 & 0xFF, t10 >> 8, t10 & 0xFF]
suma = sum(b) & 0xFF
out["dht_bytes"] = " ".join(f"0x{x:02X}" for x in b)
out["dht_suma"] = f"0x{suma:02X}"
out["dht_suma_dec"] = str(sum(b))
# Temperatura negativa: −10,1 °C -> bit 15 a 1 y 101 en el resto
tneg = 0x8000 | 101
out["dht_tneg"] = f"0x{tneg:04X}"
# Ejercicio: trama 0x01 0xB5 0x80 0x3C ?? -> HR, T y suma
e = [0x01, 0xB5, 0x80, 0x3C]
out["e_dht_hr"] = coma(((e[0] << 8) | e[1]) / 10, 1) + " %HR"
out["e_dht_t"] = coma(-(((e[2] & 0x7F) << 8) | e[3]) / 10, 1) + " °C"
out["e_dht_suma"] = f"0x{sum(e) & 0xFF:02X}"
out["e_dht_suma_dec"] = str(sum(e))

# ---------- DS18B20: resolución y tiempo de conversión ----------
for n in (9, 10, 11, 12):
    out[f"ds_res_{n}"] = coma(0.0625 * 2 ** (12 - n), 4).rstrip("0").rstrip(",") + " °C"
    out[f"ds_t_{n}"] = coma(750 / 2 ** (12 - n), 2).rstrip("0").rstrip(",") + " ms"
for nombre, raw in (("0191", 0x0191), ("FF5E", 0xFF5E), ("07D0", 0x07D0)):
    v = raw - 0x10000 if raw & 0x8000 else raw
    out[f"ds_raw_{nombre}"] = coma(v * 0.0625, 4) + " °C"
# Ejercicio: 0xFE6F
raw = 0xFE6F - 0x10000
out["e_ds_fe6f"] = coma(raw * 0.0625, 4) + " °C"
out["e_ds_fe6f_dec"] = str(raw)

# ---------- Humedad: Magnus, autocalentamiento y punto de rocío ----------
A, B = 17.62, 243.12


def es(t):  # presión de vapor de saturación, hPa
    return 6.112 * math.exp(A * t / (B + t))


def rocio(t, hr):
    g = math.log(hr / 100) + A * t / (B + t)
    return B * g / (A - g)


def hr_en(t_aire, hr_aire, t_sensor):
    return hr_aire * es(t_aire) / es(t_sensor)


out["es_25"] = coma(es(25), 1) + " hPa"
out["es_26"] = coma(es(26), 1) + " hPa"
out["hr_1k"] = coma(hr_en(25, 50, 26), 1) + " %HR"
out["hr_2k"] = coma(hr_en(25, 50, 27), 1) + " %HR"
out["dhr_dt"] = coma(hr_en(25, 50, 26) - 50, 1) + " %HR/K"
out["rocio_25_50"] = coma(rocio(25, 50), 1) + " °C"
out["rocio_20_80"] = coma(rocio(20, 80), 1) + " °C"
# Ejercicio: 22 °C y 60 %HR, sensor 1,5 K más caliente
out["e_hr_sens"] = coma(hr_en(22, 60, 23.5), 1) + " %HR"
out["e_hr_err"] = coma(hr_en(22, 60, 23.5) - 60, 1) + " %HR"
out["e_rocio_22_60"] = coma(rocio(22, 60), 1) + " °C"

# ---------- Respuesta de primer orden ----------
for tau, clave in ((1, "bme"), (8, "sht"), (60, "scd")):
    out[f"t95_{clave}"] = coma(-tau * math.log(0.05), 0) + " s"
    out[f"t99_{clave}"] = coma(-tau * math.log(0.01), 0) + " s"
out["f_3tau"] = coma(1 - math.exp(-3), 3).replace("0,", "0,")
out["pct_3tau"] = coma(100 * (1 - math.exp(-3)), 1) + " %"
out["pct_1tau"] = coma(100 * (1 - math.exp(-1)), 1) + " %"
# Ejercicio: SHT31 (τ = 8 s) pasa de 40 a 70 %HR; lectura a los 10 s
out["e_sht_10s"] = coma(40 + 30 * (1 - math.exp(-10 / 8)), 1) + " %HR"

# ---------- Presión y altitud ----------
P0 = 1013.25


def alt(p, p0=P0):
    return 44330 * (1 - (p / p0) ** (1 / 5.255))


dh = alt(P0 - 0.5) - alt(P0 + 0.5)          # metros por hPa a nivel del mar
out["m_por_hpa"] = "≈ " + coma(dh, 1) + " m/hPa"
out["alt_rel"] = "≈ " + coma(0.12 * dh, 1) + " m"
out["alt_abs"] = "≈ " + coma(1.0 * dh, 0) + " m"
out["alt_950"] = "≈ " + coma(alt(950), 0) + " m"
out["p_1000m"] = "≈ " + coma(P0 * (1 - 1000 / 44330) ** 5.255, 1) + " hPa"
# Ejercicio: 1 hPa de cambio meteorológico mal interpretado como altitud
out["e_alt_900"] = "≈ " + coma(alt(900), 0) + " m"
out["e_alt_900_p0"] = "≈ " + coma(alt(900, 1020), 0) + " m"

# ---------- SCD40 ----------
for ppm in (400, 1000, 2000):
    out[f"scd_err_{ppm}"] = "±" + coma(50 + 0.05 * ppm, 0) + " ppm"
p1000 = P0 * (1 - 1000 / 44330) ** 5.255
out["scd_factor_1000m"] = coma(p1000 / P0, 3)
out["scd_lect_1000m"] = "≈ " + coma(1000 * p1000 / P0, 0) + " ppm"
out["scd_pct_1000m"] = "≈ " + coma(100 * (1 - p1000 / P0), 0) + " %"
out["scd_p_mw"] = "≈ " + coma(15e-3 * 3.3 * 1e3, 0) + " mW"
out["scd_h_2000mah"] = "≈ " + coma(2000 / 15, 0) + " h"
# Ejercicio: Madrid ≈ 650 m (hipótesis del enunciado)
p650 = P0 * (1 - 650 / 44330) ** 5.255
out["e_scd_650_p"] = "≈ " + coma(p650, 0) + " hPa"
out["e_scd_650_lect"] = "≈ " + coma(800 * p650 / P0, 0) + " ppm"

# ---------- PMS5003 ----------
out["pms_t_trama"] = "≈ " + coma(32 * 10 / 9600 * 1e3, 1) + " ms"
# Trama de ejemplo: PM1 = 8, PM2,5 = 12, PM10 = 15 (atmosféricas, = CF1)
datos = [8, 12, 15, 8, 12, 15, 1830, 540, 98, 6, 2, 0, 0]
trama = [0x42, 0x4D, 0x00, 0x1C]
for d in datos:
    trama += [d >> 8, d & 0xFF]
s = sum(trama)
out["pms_suma"] = f"0x{s:04X}"
out["pms_suma_dec"] = str(s)
out["pms_trama_ini"] = " ".join(f"{x:02X}" for x in trama[:16])
out["pms_trama_fin"] = " ".join(f"{x:02X}" for x in trama[16:]) + f" {s >> 8:02X} {s & 0xFF:02X}"
# Consumo medio: 35 s encendido (30 s de ventilador + lectura) cada 10 min
i_med = (100 * 35 + 0.2 * 565) / 600
out["pms_i_med"] = "≈ " + coma(i_med, 1) + " mA"
out["pms_i_frac"] = "≈ " + coma(100 * i_med / 100, 0) + " %"
# Ejercicio: cada 5 min
i5 = (100 * 35 + 0.2 * 265) / 300
out["e_pms_5min"] = "≈ " + coma(i5, 1) + " mA"
out["e_pms_mah_dia"] = "≈ " + coma(i5 * 24, 0) + " mAh"

# ---------- Luz ----------
out["bh_1000"] = "≈ " + coma(1000 / 1.2, 0) + " lx"
out["bh_max"] = "≈ " + miles(65535 / 1.2) + " lx"
res = {}
for g, gn in ((2, "2"), (1, "1"), (0.25, "1_4"), (0.125, "1_8")):
    for it in (800, 100, 25):
        r = 0.0042 * (800 / it) * (2 / g)
        res[(gn, it)] = r
out["veml_res_max"] = coma(res[("2", 800)], 4) + " lx/cuenta"
out["veml_res_min"] = coma(res[("1_8", 25)], 4) + " lx/cuenta"
out["veml_lx_max"] = "≈ " + miles(65535 * res[("1_8", 25)]) + " lx"
out["veml_res_g1_100"] = coma(res[("1", 100)], 4) + " lx/cuenta"
out["veml_lib_err"] = "≈ " + coma(100 * (0.0036 / 0.0042 - 1), 0) + " %"


def veml_corr(x):
    return (((6.0135e-13 * x - 9.3924e-9) * x + 8.1488e-5) * x + 1.0023) * x


out["veml_corr_1500"] = "≈ " + miles(veml_corr(1500)) + " lx"
out["veml_corr_10000"] = "≈ " + miles(veml_corr(10000)) + " lx"
# Ejercicio: 2500 cuentas con ganancia ×1 y 100 ms
lx = 2500 * res[("1", 100)]
out["e_veml_lx"] = "≈ " + coma(lx, 0) + " lx"
out["e_veml_corr"] = "≈ " + coma(veml_corr(lx), 0) + " lx"

# ---------- Humedad de suelo: calibración en dos puntos ----------
mv_aire, mv_agua = 2800, 1400
out["suelo_2100"] = coma(100 * (mv_aire - 2100) / (mv_aire - mv_agua), 0) + " %"
out["e_suelo_pct"] = coma(100 * (2650 - 1900) / (2650 - 1250), 0) + " %"

# ---------- MQ-135 ----------
out["mq_p_cal"] = "≈ " + coma(5 ** 2 / 33, 2) + " W"
out["mq_i_cal"] = "≈ " + coma(5 / 33 * 1e3, 0) + " mA"
rl = 20e3
r12 = 22e3 + 33e3
rl_ef = rl * r12 / (rl + r12)
out["mq_kdiv"] = coma(33 / 55, 2)
out["mq_vmax_adc"] = coma(5 * 33 / 55, 1) + " V"
out["mq_rl_ef"] = "≈ " + coma(rl_ef / 1e3, 1) + " kΩ"
vout = 1.2
out["mq_rs_12"] = "≈ " + coma(rl_ef * (5 - vout) / vout / 1e3, 1) + " kΩ"
out["mq_rs_12_sin"] = "≈ " + coma(rl * (5 - vout) / vout / 1e3, 1) + " kΩ"
out["mq_err_div"] = "≈ " + coma(100 * (rl / rl_ef - 1), 0) + " %"
# Ejercicio: RL = 10 kΩ, Vout = 2,0 V, sin divisor
out["e_mq_rs"] = "≈ " + coma(10e3 * (5 - 2.0) / 2.0 / 1e3, 1) + " kΩ"
out["e_mq_ratio"] = coma(10e3 * (5 - 2.0) / 2.0 / 30e3, 2)

# ---------- Bus I2C con siete módulos ----------
K = math.log(0.7 / 0.3)
for r, clave in ((10e3, "10k"), (4.7e3, "4k7")):
    req = r / 7
    out[f"bus_r_{clave}"] = "≈ " + (coma(req / 1e3, 2) + " kΩ" if req >= 1e3 else coma(req, 0) + " Ω")
    out[f"bus_i_{clave}"] = "≈ " + coma((3.3 - 0.4) / req * 1e3, 1) + " mA"
cb = 7 * 10 + 10 + 0.5 * 60        # pF: módulos, ESP32 y 50 cm de cable
out["bus_cb"] = f"{cb:.0f} pF"
out["bus_tr_10k"] = "≈ " + coma(K * (10e3 / 7) * cb * 1e-12 * 1e9, 0) + " ns"
out["bus_rmax_std"] = "≈ " + coma(1000e-9 / (K * cb * 1e-12) / 1e3, 1) + " kΩ"
out["bus_rmax_fast"] = "≈ " + coma(300e-9 / (K * cb * 1e-12) / 1e3, 1) + " kΩ"
# Ejercicio: cuántos módulos de 10 kΩ caben sin pasar de 3 mA
nmax = math.floor(3e-3 / ((3.3 - 0.4) / 10e3))
out["e_bus_nmax"] = str(nmax)

# ---------- Claves añadidas para ejercicios y soluciones ----------
out["e_sht_1pct"] = "≈ " + coma(8 * math.log(30 / 1), 0) + " s"
out["e_alt_diff"] = "≈ " + coma(alt(900, 1020) - alt(900), 0) + " m"
out["scd_err_800"] = "±" + coma(50 + 0.05 * 800, 0) + " ppm"
out["e_scd_650_err"] = "≈ " + coma(800 - 800 * p650 / P0, 0) + " ppm"
out["e_mq_h"] = "≈ " + coma(2000 / (5 / 33 * 1e3), 0) + " h"
out["bh_max_mt31"] = "≈ " + miles(65535 / 1.2 * 69 / 31) + " lx"
out["bh_res_mt254"] = "≈ " + coma(1 / 1.2 * 69 / 254, 2) + " lx"
out["ds_8_seq"] = coma(8 * 750 / 1000, 0) + " s"
out["ds_8_10b"] = coma(8 * 187.5 / 1000, 1) + " s"
out["ah_25_50"] = "≈ " + coma(216.7 * (0.5 * es(25)) / (273.15 + 25), 1) + " g/m³"
out["e_veml_lim"] = "100 lx"
out["e_ds_fe6f_dec"] = str(raw).replace("-", "−")

print(json.dumps(out, ensure_ascii=False, indent=1))
