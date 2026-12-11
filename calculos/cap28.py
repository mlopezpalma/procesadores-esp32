"""Capítulo 28 — números calculados: BLDC, DShot, seis pasos, FOC, AS5600 y baterías.

Fuentes y hipótesis:
- kT ≈ 8,27/kV: deducción del capítulo (python/control/bldc.py), kV con la tensión entre fases de pico.
- DShot: tiempos de dshot_definitions.h de DShotRMT 0.9.5 y su truncado a ticks de 125 ns (RMT a 8 MHz);
  intervalo mínimo entre tramas de DShotRMT.cpp: 2·int(bit·16) + 20 µs.
- SimpleFOC 2.4.0: MCPWM a 160 MHz (esp32_driver_mcpwm.h), 25 kHz por defecto, contador arriba-abajo
  (periodo = 160 MHz / f / 2); LEDC de 10 bits en los chips sin MCPWM (esp32_ledc_mcu.cpp).
- AS5600: 12 bits y dirección 0x36 (hoja de datos de ams OSRAM y AS5600_I2C de SimpleFOC).
- Motor de dron de ejemplo (hipótesis): 1950 kV, 7 pares de polos, batería 4S.
- Motor de cardán de ejemplo (hipótesis): 7 pares de polos, 10 Ω por fase.
- Batería: 3,7 V nominales y 4,2 V de carga completa por celda (valores habituales de las celdas
  LiPo; compruébalo en la hoja de la tuya); resistencia interna de 5 mΩ por celda (hipótesis).
Imprime un único JSON {clave: texto ya formateado}.
"""
import json
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "python"))
from control import bldc, foc  # noqa: E402
from decodificadores import dshot  # noqa: E402


def es(x, dec=1):
    return f"{x:,.{dec}f}".replace(",", " ").replace(".", ",").replace("-", "−")


r = {}
# ------------------------------------------------------------- kV y kT
r["k_960"] = f"≈ {es(60 / (2 * math.pi), 3)}"
r["k_827"] = f"≈ {es(math.sqrt(3) / 2 * 60 / (2 * math.pi), 2)}"
KV, P = 1950, 7
V4S, V4S_NOM = 4 * 4.2, 4 * 3.7
r["v4s"] = f"{es(V4S, 1)} V"
r["v4s_nom"] = f"{es(V4S_NOM, 1)} V"
r["kt_1950"] = f"≈ {es(bldc.kt_desde_kv(KV) * 1e3, 2)} mN·m/A"
r["ke_1950"] = f"≈ {es(bldc.ke_fase(KV) * 1e3, 2)} mV·s/rad"
rpm = bldc.rpm_vacio(KV, V4S)
r["rpm_vacio"] = f"≈ {es(rpm, 0)} rpm"
r["erpm"] = f"≈ {es(bldc.erpm(rpm, P), 0)} eRPM"
fe = bldc.erpm(rpm, P) / 60
r["fe"] = f"≈ {es(fe / 1e3, 2)} kHz"
r["conm_s"] = f"≈ {es(6 * fe, 0)} conmutaciones/s"
r["t_sector"] = f"≈ {es(1e6 / (6 * fe), 1)} µs"
r["par_20a"] = f"≈ {es(bldc.kt_desde_kv(KV) * 20 * 1e3, 0)} mN·m"
# motor de cardán: lo que deja pasar V_LIMITE = 3 V en 10 Ω
r["gimbal_i"] = f"{es(3 / 10, 1)} A"
r["gimbal_p"] = f"≈ {es(3 * (0.3 / math.sqrt(2)) ** 2 * 10, 2)} W"

# ------------------------------------------------------------------ DShot
for modo in (150, 300, 600, 1200):
    bit, t1, t0 = dshot.tiempos(modo)
    r[f"bit_{modo}"] = f"{es(bit, 2)} µs"
    r[f"trama_{modo}"] = f"≈ {es(16 * bit, 1)} µs"
    r[f"kbit_{modo}"] = f"{modo} kbit/s"
for modo in (300, 600):
    bit, t1, t0 = dshot.tiempos(modo, tick_us=0.125)
    r[f"rmt_bit_{modo}"] = f"{es(bit, 3)} µs"
    r[f"rmt_t1_{modo}"] = f"{es(t1, 3)} µs"
    r[f"rmt_t0_{modo}"] = f"{es(t0, 3)} µs"
    r[f"rmt_err_{modo}"] = f"≈ {es(100 * (bit / dshot.TIEMPOS_US[modo][0] - 1), 1)} %"
    r[f"rmt_ticks_{modo}"] = str(int(dshot.TIEMPOS_US[modo][0] * 8))
bit6, t16, t06 = dshot.tiempos(600, tick_us=0.125)
r["rmt_pc1_600"] = f"≈ {es(100 * t16 / bit6, 0)} %"
r["rmt_pc0_600"] = f"≈ {es(100 * t06 / bit6, 0)} %"
r["muestras_24"] = f"≈ {es(dshot.TIEMPOS_US[600][0] * 24, 0)}"
r["pct_10"] = str(dshot.acelerador_porcentaje(10))
r["t1h_600"] = f"{es(dshot.TIEMPOS_US[600][1], 2)} µs"
r["t0h_600"] = f"{es(dshot.TIEMPOS_US[600][1] / 2, 3)} µs"
intervalo_300 = 2 * int(dshot.TIEMPOS_US[300][0] * 16) + 20
r["intervalo_300"] = f"{intervalo_300} µs"
r["fmax_300"] = f"≈ {es(1e3 / intervalo_300, 1)} kHz"
r["crc_ej_d"] = f"0x{1046 << 1:03X}"
r["crc_ej_x"] = f"0x{(1046 << 1) ^ ((1046 << 1) >> 4) ^ ((1046 << 1) >> 8):03X}"
r["crc_ej"] = f"0x{dshot.crc_dshot(1046 << 1):X}"
r["trama_ej"] = f"0x{dshot.trama(1046):04X}"
r["trama_ej_bin"] = " ".join(f"{dshot.trama(1046):016b}"[i:i + 4] for i in range(0, 16, 4))
r["crc_ej_inv"] = f"0x{dshot.crc_dshot(1046 << 1, True):X}"
r["pct_50"] = str(dshot.acelerador_porcentaje(50))
r["pct_15"] = str(dshot.acelerador_porcentaje(15))
r["resol_dshot"] = f"{es(100 / 2000, 2)} %"
r["pwm_trama"] = "20 ms"
r["dshot_vs_pwm"] = f"≈ {es(20000 / (16 * dshot.TIEMPOS_US[600][0]), 0)}"

# --------------------------------------------------------- seis pasos y FOC
r["rizado_6p"] = f"≈ {es(100 * (1 - math.cos(math.pi / 6)), 1)} %"
r["cos30"] = f"≈ {es(math.cos(math.pi / 6), 3)}"
VB = 12.0
r["spwm_12"] = f"{es(foc.amplitud_maxima(foc.spwm, VB), 1)} V"
r["svpwm_12"] = f"≈ {es(foc.amplitud_maxima(foc.svpwm, VB), 2)} V"
r["svpwm_ganancia"] = f"≈ {es(100 * (2 / math.sqrt(3) - 1), 1)} %"
r["hex_radio"] = f"{es(2 / 3 * VB, 0)} V"
r["linea_12"] = f"≈ {es(math.sqrt(3) * VB / math.sqrt(3), 0)} V"
r["mcpwm_cuentas"] = es(160e6 / 25e3 / 2, 0)
r["mcpwm_bits"] = f"≈ {es(math.log2(160e6 / 25e3 / 2), 1)} bits"
r["ledc_cuentas"] = es(1024, 0)

# ----------------------------------------------------------------- AS5600
r["as_cuenta"] = f"≈ {es(360 / 4096, 3)}°"
r["as_elec"] = f"≈ {es(4096 / 7, 0)}"
r["as_elec_grados"] = f"≈ {es(360 * 7 / 4096, 2)}°"
bits_i2c = 1 + 9 + 9 + 1 + 9 + 18 + 1      # S, dir+W, registro, Sr, dir+R, 2 bytes, P
r["i2c_bits"] = str(bits_i2c)
r["i2c_400"] = f"≈ {es(bits_i2c / 400e3 * 1e6, 0)} µs"
r["i2c_1000"] = f"≈ {es(bits_i2c / 1e6 * 1e6, 0)} µs"
r["lazo_400"] = f"≈ {es(400e3 / bits_i2c / 1e3, 1)} kHz"
r["lazo_1000"] = f"≈ {es(1e6 / bits_i2c / 1e3, 1)} kHz"
# a 3000 rpm, cuánto gira el campo entre dos lecturas a 400 kHz
w_e = 3000 / 60 * 2 * math.pi * 7
r["giro_120us"] = f"≈ {es(math.degrees(w_e * bits_i2c / 400e3), 0)}°"

# ----------------------------------------------------------------- baterías
CAP, C = 1.5, 75
r["bat_wh"] = f"≈ {es(V4S_NOM * CAP, 1)} Wh"
r["bat_imax"] = f"{es(CAP * C, 1)} A"
r["bat_cc"] = f"≈ {es(V4S / (4 * 0.005), 0)} A"
r["bat_corte"] = f"{es(4 * 3.3, 1)} V"

# ------------------------------------------------- soluciones de los ejercicios
rpm1 = bldc.rpm_vacio(920, 3 * 4.2)
r["s1_rpm"] = f"≈ {es(rpm1, 0)} rpm"
r["s1_kt"] = f"≈ {es(bldc.kt_desde_kv(920) * 1e3, 2)} mN·m/A"
r["s1_par"] = f"≈ {es(bldc.kt_desde_kv(920) * 15, 3)} N·m"
r["s2_erpm"] = f"{es(bldc.erpm(10000, 7), 0)} eRPM"
fe2 = bldc.erpm(10000, 7) / 60
r["s2_fe"] = f"≈ {es(fe2, 1)} Hz"
r["s2_conm"] = f"{es(6 * fe2, 0)}"
r["s2_sector"] = f"≈ {es(1e6 / (6 * fe2), 1)} µs"
d3 = 1000 << 1
r["s3_d"] = f"0x{d3:03X}"
r["s3_d4"] = f"0x{d3 >> 4:02X}"
r["s3_d8"] = f"0x{d3 >> 8:X}"
r["s3_x"] = f"0x{d3 ^ (d3 >> 4) ^ (d3 >> 8):03X}"
r["s3_crc"] = f"0x{dshot.crc_dshot(d3):X}"
r["s3_trama"] = f"0x{dshot.trama(1000):04X}"
r["s3_bin"] = " ".join(f"{dshot.trama(1000):016b}"[i:i + 4] for i in range(0, 16, 4))
r["s3_crc_inv"] = f"0x{dshot.crc_dshot(d3, True):X}"
r["s3_trama_inv"] = f"0x{dshot.trama(1000, bidireccional=True):04X}"
iv4 = 2 * int(dshot.TIEMPOS_US[600][0] * 16) + 20
r["s4_int"] = f"{iv4} µs"
r["s4_f"] = f"≈ {es(1e6 / iv4, 0)} tramas/s"
b5, t15, t05 = dshot.tiempos(150, tick_us=0.125)
r["s5_nb"] = str(int(dshot.TIEMPOS_US[150][0] * 8))
r["s5_n1"] = str(int(dshot.TIEMPOS_US[150][1] * 8))
r["s5_n0"] = str(int(dshot.TIEMPOS_US[150][1] * 8) >> 1)
r["s5_bit"] = f"{es(b5, 3)} µs"
r["s5_t1"] = f"{es(t15, 2)} µs"
r["s5_t0"] = f"{es(t05, 2)} µs"
r["s5_err"] = f"≈ {es(100 * (b5 / dshot.TIEMPOS_US[150][0] - 1), 1)} %"
al7, be7 = foc.clarke(1.0, -0.5, -0.5)
d30, q30 = foc.park(al7, be7, math.radians(30))
d90, q90 = foc.park(al7, be7, math.radians(90))
r["s7_al"] = f"{es(float(al7), 0)} A"
r["s7_be"] = f"{es(abs(float(be7)), 0)} A"
r["s7_d30"] = f"≈ {es(float(d30), 3)} A"
r["s7_q30"] = f"{es(float(q30), 1)} A"
r["s7_d90"] = f"{es(abs(float(d90)), 0)} A"
r["s7_q90"] = f"{es(float(q90), 0)} A"
r["s8_spwm"] = f"{es(24 / 2, 0)} V"
r["s8_svpwm"] = f"≈ {es(24 / math.sqrt(3), 2)} V"
r["s8_ll_spwm"] = f"≈ {es(math.sqrt(3) * 12, 2)} V"
r["s8_ll_svpwm"] = f"{es(24, 0)} V"
r["s9_cuentas"] = f"≈ {es(4096 / 11, 1)}"
r["s9_grados"] = f"≈ {es(360 * 11 / 4096, 3)}°"
r["s9_vel"] = f"{es(300 / 60 * 360 * 11, 0)} °/s"
r["s9_giro"] = f"≈ {es(300 / 60 * 360 * 11 * 48e-6, 2)}°"
r["s10_nom"] = f"{es(6 * 3.7, 1)} V"
r["s10_max"] = f"{es(6 * 4.2, 1)} V"
r["s10_wh"] = f"≈ {es(6 * 3.7 * 2.2, 1)} Wh"
r["s10_i"] = f"{es(2.2 * 50, 0)} A"
r["s10_corte"] = f"{es(6 * 3.3, 1)} V"
irms13 = math.sqrt(2 / (3 * 12))
r["s13_irms"] = f"≈ {es(irms13, 3)} A"
r["s13_ipico"] = f"≈ {es(irms13 * math.sqrt(2), 3)} A"
r["s13_v"] = f"≈ {es(irms13 * math.sqrt(2) * 12, 1)} V"
r["s14_tol"] = "15 %"
print(json.dumps(r, ensure_ascii=False))
