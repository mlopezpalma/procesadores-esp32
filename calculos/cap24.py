"""Capítulo 24 — números calculados: relé, optoacoplador, MOSFET, WS2812, zumbador y MAX98357A.

Fuentes de los datos de partida (todas citadas en el capítulo):
- Relé Songle SRD-05VDC-SL-C: bobina de 70 Ω y 0,36 W a 5 V; actuación ≤ 10 ms y liberación ≤ 5 ms; tensión de
  liberación ≥ 10 % de la nominal (hoja de datos de Songle; ficha LCSC C35449).
  La inductancia de la bobina NO está en la hoja: L = 0,1 H es una HIPÓTESIS (pendiente de medir con un LCR).
- 1N4007 (onsemi): 1 A, 1000 V; VF ≤ 1,1 V a 1 A. Se toma VF = 0,8 V a 71 mA (hipótesis, por debajo del máximo).
- 2N2222A (onsemi): VCEO = 40 V.
- PC817 (Sharp): CTR 50–600 % a IF = 5 mA y VCE = 5 V; VF = 1,2 V típ. a 20 mA; VCE(sat) ≤ 0,2 V.
- AO3400A (Alpha & Omega, rev. 3.1, julio de 2023): RDS(on) < 26,5 mΩ (10 V), < 32 mΩ (4,5 V), < 48 mΩ (2,5 V);
  RθJA en régimen permanente 125 °C/W máx.; TJ máx. 150 °C.
- WS2812 (Adafruit NeoPixel Überguide, «Powering NeoPixels»): hasta 60 mA por LED en blanco; regla de 20 mA.
  Trama de 800 kbit/s (1,25 µs por bit) y 24 bits por LED; VIH = 0,7·VDD (hoja WS2812B).
- MAX98357A (Analog Devices): 2,5–5,5 V; 3,2 W en 4 Ω a 5 V; 92 % de eficiencia (8 Ω, 1 W); 2,4 mA en reposo.
Imprime un único JSON {clave: texto ya formateado}.
"""
import json
import math


def es(x, dec=1):
    return f"{x:.{dec}f}".replace(".", ",").replace("-", "−")


def miles(n):
    return f"{n:,.0f}".replace(",", " ")


r = {}

# --- Relé ------------------------------------------------------------------
V_BOB, R_BOB = 5.0, 70.0
L_BOB = 0.1                      # H, hipótesis
C_PAR = 100e-12                  # F, capacidad parásita supuesta del nudo
T_APAGADO = 100e-9               # s, apagado rápido del transistor (cota)
VF_DIODO = 0.8                   # V a 71 mA (hipótesis)
VZ = 24.0                        # V, zéner de la variante rápida
I_BOB = V_BOB / R_BOB
I_LIB = 0.10 * V_BOB / R_BOB     # liberación a la tensión mínima (10 %)
r["i_bobina"] = f"≈ {es(I_BOB * 1e3, 1)} mA"
r["p_bobina"] = f"≈ {es(V_BOB * I_BOB, 2)} W"
r["e_bobina"] = f"≈ {es(0.5 * L_BOB * I_BOB**2 * 1e6, 0)} µJ"
r["v_didt"] = f"≈ {es(L_BOB * I_BOB / T_APAGADO / 1e3, 0)} kV"
v_lc = I_BOB * math.sqrt(L_BOB / C_PAR)
r["v_lc"] = f"≈ {miles(round(v_lc, -1))} V"
r["f_lc"] = f"≈ {es(1 / (2 * math.pi * math.sqrt(L_BOB * C_PAR)) / 1e3, 0)} kHz"
r["vce_diodo"] = f"≈ {es(V_BOB + VF_DIODO, 1)} V"
tau = L_BOB / R_BOB
r["tau_bobina"] = f"≈ {es(tau * 1e3, 2)} ms"


def t_caida(v_extra):
    """Tiempo hasta que la corriente baja a I_LIB con L di/dt = −(R·i + v_extra)."""
    i0 = v_extra / R_BOB
    return tau * math.log((I_BOB + i0) / (I_LIB + i0))


r["i_liberacion"] = f"≈ {es(I_LIB * 1e3, 1)} mA"
r["t_lib_diodo"] = f"≈ {es(t_caida(VF_DIODO) * 1e3, 1)} ms"
r["t_lib_zener"] = f"≈ {es(t_caida(VF_DIODO + VZ) * 1e3, 2)} ms"
r["vce_zener"] = f"≈ {es(V_BOB + VF_DIODO + VZ, 1)} V"
# Resistencia de base con β forzada de 20 y VBE ≈ 0,7 V (hipótesis)
ib = I_BOB / 20
r["ib_rele"] = f"≈ {es(ib * 1e3, 1)} mA"
r["rb_calc"] = f"≈ {es((3.3 - 0.7) / ib, 0)} Ω"
r["ib_680"] = f"≈ {es((3.3 - 0.7) / 680 * 1e3, 1)} mA"
r["beta_680"] = f"≈ {es(I_BOB / ((3.3 - 0.7) / 680), 0)}"

# --- Optoacoplador PC817 ---------------------------------------------------
VF_OPTO, IF_OBJ = 1.2, 5e-3
r["r_led_opto"] = f"{es((3.3 - VF_OPTO) / IF_OBJ, 0)} Ω"
r["if_390"] = f"≈ {es((3.3 - VF_OPTO) / 390 * 1e3, 1)} mA"
ic_min = 0.5 * IF_OBJ
r["ic_min_opto"] = f"{es(ic_min * 1e3, 1)} mA"
r["rc_min_opto"] = f"≈ {es((5 - 0.2) / ic_min / 1e3, 2)} kΩ"
r["ic_47k"] = f"≈ {es((5 - 0.2) / 4700 * 1e3, 2)} mA"
r["margen_47k"] = f"≈ {es(ic_min / ((5 - 0.2) / 4700), 1)}"

# --- MOSFET AO3400A --------------------------------------------------------
I_TIRA, V_TIRA = 2.0, 12.0       # tira LED de 12 V y 2 A (hipótesis del ejemplo)
RDS = {"10": 0.0265, "45": 0.032, "25": 0.048}
RTH, TJMAX, TA = 125.0, 150.0, 25.0
K_TEMP = 1.5                     # aumento de RDS(on) en caliente (lectura de la figura 4; compruébalo)
p_25 = I_TIRA**2 * RDS["25"]
p_10 = I_TIRA**2 * RDS["10"]
r["p_tira"] = f"{es(V_TIRA * I_TIRA, 0)} W"
r["p_mos_25"] = f"≈ {es(p_25 * 1e3, 0)} mW"
r["p_mos_10"] = f"≈ {es(p_10 * 1e3, 0)} mW"
r["dt_mos_25"] = f"≈ {es(p_25 * RTH, 0)} °C"
r["tj_mos_25"] = f"≈ {es(TA + p_25 * RTH, 0)} °C"
r["v_ds_25"] = f"≈ {es(I_TIRA * RDS['25'] * 1e3, 0)} mV"
p_max_40 = (TJMAX - 40) / RTH
r["pmax_40"] = f"≈ {es(p_max_40, 2)} W"
r["imax_40"] = f"≈ {es(math.sqrt(p_max_40 / (RDS['25'] * K_TEMP)), 1)} A"
r["imax_40_frio"] = f"≈ {es(math.sqrt(p_max_40 / RDS['25']), 1)} A"
T_CONM = 100e-9                  # s, cada transición (hipótesis; mídelo con el osciloscopio)


def p_sw(f, v=V_TIRA, i=I_TIRA, t=T_CONM):
    return 0.5 * v * i * (2 * t) * f


for f in (1000, 5000, 20000):
    r[f"psw_{f // 1000}k"] = f"≈ {es(p_sw(f) * 1e3, 0)} mW"
r["i_puerta"] = f"≈ {es(3.3 / 100 * 1e3, 0)} mA"
# Disipación al 50 % de ciclo (conducción proporcional a D)
r["p_mos_50"] = f"≈ {es(0.5 * p_25 * 1e3, 0)} mW"

# --- WS2812 ----------------------------------------------------------------
for n in (60, 144):
    r[f"ws_{n}_max"] = f"{es(n * 0.060, 2)} A"
    r[f"ws_{n}_regla"] = f"{es(n * 0.020, 2)} A"
    r[f"ws_{n}_w"] = f"{es(n * 0.060 * 5, 1)} W"
T_BIT = 1.25e-6
r["t_led"] = f"{es(24 * T_BIT * 1e6, 0)} µs"
for n in (60, 144, 300):
    t = n * 24 * T_BIT
    r[f"trama_{n}"] = f"{es(t * 1e3, 2)} ms"
    r[f"fps_{n}"] = f"≈ {es(1 / (t + 280e-6), 0)} imágenes/s"
    r[f"fps_{n}_50"] = f"≈ {es(1 / (t + 50e-6), 0)} imágenes/s"
# Caída en los raíles de una tira de 1 m alimentada por un extremo (carga repartida: ΔV = I·R/2)
R_RAIL = 0.1                     # Ω por metro y por raíl (hipótesis, pendiente de medir)
for n in (60, 144):
    i = n * 0.060
    r[f"caida_{n}"] = f"≈ {es(i * 2 * R_RAIL / 2, 2)} V"
    r[f"caida_{n}_dos"] = f"≈ {es(i * 2 * R_RAIL / 8, 2)} V"
r["vih_5"] = f"{es(0.7 * 5.0, 1)} V"
r["vih_43"] = f"≈ {es(0.7 * 4.3, 1)} V"
# Limitador del programa 24b: 60 LED, 1000 mA, 1 mA en reposo por LED (supuesto)
N, PRES, REPOSO = 60, 1000.0, 1.0
blanco = N * REPOSO + N * 3 * 20.0
arcoiris = N * REPOSO + N * (255 + 127.5) / 255 * 20.0   # media del tono HSV saturado
r["lim_blanco"] = f"{miles(blanco)} mA"
r["lim_arcoiris"] = f"{miles(arcoiris)} mA"
r["fac_blanco"] = f"≈ {es((PRES - N * REPOSO) / (blanco - N * REPOSO), 2)}"
r["fac_arcoiris"] = f"≈ {es((PRES - N * REPOSO) / (arcoiris - N * REPOSO), 2)}"

# --- Zumbador y MAX98357A --------------------------------------------------
r["fmin_tono_40"] = f"≈ {es(40e6 / (1024 * 2**10), 0)} Hz"
r["semitono"] = f"≈ {es(2 ** (1 / 12), 4)}"
r["do4"] = f"≈ {es(440 * 2 ** (-9 / 12), 2)} Hz"
r["bclk_16k"] = f"{es(16000 * 16 * 2 / 1e3, 0)} kHz"
r["bclk_44k"] = f"{es(44100 * 16 * 2 / 1e6, 4)} MHz"
r["db_paso"] = f"≈ {es(20 * math.log10(1.4125), 2)} dB"
r["dbfs_025"] = f"≈ {es(20 * math.log10(0.25), 1)} dBFS"
p_max8 = 5.0**2 / (2 * 8)
p_max4 = 5.0**2 / (2 * 4)
r["p_ideal_8"] = f"≈ {es(p_max8, 2)} W"
r["p_ideal_4"] = f"≈ {es(p_max4, 2)} W"
r["p_025_8"] = f"≈ {es(p_max8 * 0.25**2 * 1e3, 0)} mW"
r["i_pico_8"] = f"≈ {es(5.0 / 8 * 1e3, 0)} mA"
# Las dos medias cuentan los 2,4 mA de reposo del MAX98357A, con el mismo criterio
I_REPOSO_AMP = 2.4e-3
r["i_media_025"] = f"≈ {es((p_max8 * 0.25**2 / 0.92 / 5.0 + I_REPOSO_AMP) * 1e3, 0)} mA"
r["i_media_max"] = f"≈ {es((p_max8 / 0.92 / 5.0 + I_REPOSO_AMP) * 1e3, 0)} mA"
r["bloque_ms"] = f"{es(256 / 16000 * 1e3, 0)} ms"

# --- Ejercicios ------------------------------------------------------------
# 1. Relé de 12 V con bobina de 400 Ω, β forzada 20 desde 3,3 V
i1 = 12 / 400
r["e1_i"] = f"{es(i1 * 1e3, 0)} mA"
r["e1_p"] = f"{es(12 * i1, 2)} W"
r["e1_ib"] = f"{es(i1 / 20 * 1e3, 1)} mA"
r["e1_rb"] = f"≈ {es((3.3 - 0.7) / (i1 / 20) / 1e3, 2)} kΩ"
# 2. L = 0,2 H, I = 30 mA, C = 50 pF
r["e2_e"] = f"{es(0.5 * 0.2 * 0.03**2 * 1e6, 0)} µJ"
r["e2_v"] = f"≈ {miles(round(0.03 * math.sqrt(0.2 / 50e-12), -1))} V"
# 3. PC817 con IF = 10 mA, salida a 12 V
r["e3_r"] = f"{es((3.3 - 1.2) / 10e-3, 0)} Ω"
r["e3_ic"] = f"{es(0.5 * 10e-3 * 1e3, 0)} mA"
r["e3_rc"] = f"≈ {es((12 - 0.2) / 5e-3 / 1e3, 2)} kΩ"
# 4. 30 LED en blanco a 128
i4 = 30 * 3 * 20.0 * 128 / 255
r["e4_i"] = f"≈ {es(i4, 0)} mA"
r["e4_i_max"] = f"{es(30 * 0.060, 1)} A"
# 5. AO3400A con 3 A, 48 mΩ, 125 °C/W, 30 °C
p5 = 3**2 * 0.048
r["e5_p"] = f"≈ {es(p5, 2)} W"
r["e5_dt"] = f"≈ {es(p5 * 125, 0)} °C"
r["e5_tj"] = f"≈ {es(30 + p5 * 125, 0)} °C"
r["e5_tj_caliente"] = f"≈ {es(30 + p5 * K_TEMP * 125, 0)} °C"
# 6. Liberación con diodo y con zéner de 12 V
r["e6_diodo"] = r["t_lib_diodo"]
r["e6_zener"] = f"≈ {es(t_caida(VF_DIODO + 12) * 1e3, 2)} ms"
r["e6_vce"] = f"≈ {es(5 + VF_DIODO + 12, 1)} V"
# 7. 300 LED
r["e7_trama"] = r["trama_300"]
r["e7_fps"] = r["fps_300"]
r["e7_t_100"] = "10 ms"
# 9. BCLK a 44,1 kHz
r["e9_bclk"] = r["bclk_44k"]
r["e9_bloque"] = f"≈ {es(256 / 44100 * 1e3, 1)} ms"
# 10. Conmutación frente a conducción
r["e10_ratio_20k"] = f"≈ {es(p_sw(20000) / p_25 * 100, 0)} %"
# 11. Diseño: solenoide de 12 V, 12 Ω, 20 mH, AO3400A (VDS = 30 V) con un margen del 80 %
V11, R11, L11 = 12.0, 12.0, 0.020
I11 = V11 / R11
vz_max = 0.8 * 30 - V11 - VF_DIODO
VZ11 = 10.0
r["e11_i"] = f"{es(I11, 0)} A"
r["e11_vz_max"] = f"≈ {es(vz_max, 1)} V"
r["e11_vds"] = f"≈ {es(V11 + VF_DIODO + VZ11, 1)} V"
tau11 = L11 / R11
r["e11_tau"] = f"≈ {es(tau11 * 1e3, 2)} ms"


def t11(v):
    i0 = v / R11
    return tau11 * math.log((I11 + i0) / (0.1 * I11 + i0))


r["e11_t_diodo"] = f"≈ {es(t11(VF_DIODO) * 1e3, 1)} ms"
r["e11_t_zener"] = f"≈ {es(t11(VF_DIODO + VZ11) * 1e3, 2)} ms"
r["e11_p"] = f"≈ {es(I11**2 * 0.048 * 1e3, 0)} mW"
r["e11_dt"] = f"≈ {es(I11**2 * 0.048 * 125, 0)} °C"
r["e11_e"] = f"{es(0.5 * L11 * I11**2 * 1e3, 0)} mJ"
# 12. Recuadro de IA: 30 LED en blanco, presupuesto de 800 mA
p12 = 30 * 1.0 + 30 * 3 * 20.0
r["e12_pedida"] = f"{miles(p12)} mA"
r["e12_factor"] = f"≈ {es((800 - 30) / (p12 - 30), 2)}"
r["e7_periodo"] = f"≈ {es((300 * 24 * T_BIT + 280e-6) * 1e3, 2)} ms"
# 13. Entrada de 24 V con PC817 a IF = 5 mA
r13 = (24 - 1.2) / 5e-3
r["e13_r"] = f"≈ {es(r13 / 1e3, 2)} kΩ"
r["e13_p"] = f"≈ {es(5e-3**2 * r13 * 1e3, 0)} mW"
r["e13_if_30"] = f"≈ {es((30 - 1.2) / 4700 * 1e3, 1)} mA"

print(json.dumps(r, ensure_ascii=False))
