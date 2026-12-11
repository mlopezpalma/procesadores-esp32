"""Capítulo 16 (RMT): ticks, WS2812 e infrarrojos NEC.

Imprime un único JSON {clave: texto ya formateado} para el maquetador.
Datos y fuentes:
  - duración de cada mitad de símbolo RMT: campo de 15 bits
    (rmt_data_t en esp32-hal-rmt.h) -> 32 767 ticks como máximo;
  - reloj de origen del RMT: 80 MHz en ESP32, S3 y C3 (APB) y en C6
    (PLL_F80M); 32 MHz en H2 (XTAL) (clk_tree_defs.h, ESP-IDF 5.5);
  - WS2812B (hoja de datos de Worldsemi): T0H 0,4 µs, T1H 0,8 µs,
    T0L 0,85 µs, T1L 0,45 µs (±150 ns), RES > 50 µs, VIH = 0,7·VDD,
    24 bits por LED;
  - NEC (ejemplo ir_nec_transceiver de ESP-IDF): 9000 + 4500 µs de
    cabecera, ráfaga de 560 µs, silencios de 560 µs (0) y 1690 µs (1),
    repetición 9000 + 2250 + 560 µs; portadora de 38 kHz al 33 %.
Hipótesis: reinicio de 50 µs entre imágenes en los cálculos de tira.
"""
import json
import math


def num(x, dec=1):
    """Número con coma decimal y punto de millares."""
    s = f"{x:,.{dec}f}"
    return s.replace(",", " ").replace(".", ",").replace(" ", ".")


r = {}
MAX_TICKS = 2 ** 15 - 1
r["max_ticks"] = num(MAX_TICKS, 0)
for f, nombre in ((8e6, "8"), (1e6, "1"), (80e6, "80"), (10e6, "10")):
    tick = 1 / f
    r[f"tick_{nombre}"] = ("1 µs" if f == 1e6 else
                           f"{num(tick * 1e9, 1 if f == 80e6 else 0)} ns")
    d = MAX_TICKS * tick
    r[f"dur_max_{nombre}"] = (f"≈ {num(d * 1e3, 1)} ms" if d >= 1e-3
                              else f"≈ {num(d * 1e6, 1)} µs")
# divisores enteros: 80 MHz / 8 MHz y 32 MHz / 8 MHz
r["div_80_8"] = "10"
r["div_32_8"] = "4"
r["f_min_rmtinit"] = "312,5 kHz"     # 80 MHz / 256 (esp32-hal-rmt.c)
r["f_min_calc"] = f"{num(80e6 / 256 / 1e3, 1)} kHz"

# ---- WS2812
T0H, T0L, T1H, T1L = 0.40e-6, 0.85e-6, 0.80e-6, 0.45e-6
bit = T0H + T0L
r["ws_bit"] = f"{num(bit * 1e6, 2)} µs"
r["ws_kbps"] = f"{num(1 / bit / 1e3, 0)} kbit/s"
r["ws_led"] = f"{num(24 * bit * 1e6, 0)} µs"
# con los ticks del proyecto 16a (8 MHz): 3+7 y 6+4 ticks
r["ws_16a_t0h"] = f"{num(3 * 125, 0)} ns"
r["ws_16a_t0l"] = f"{num(7 * 125, 0)} ns"
r["ws_16a_t1h"] = f"{num(6 * 125, 0)} ns"
r["ws_16a_t1l"] = f"{num(4 * 125, 0)} ns"
r["ws_16a_bit"] = f"{num(10 * 0.125, 3)} µs"
for n in (8, 60, 144, 300):
    t = n * 24 * bit + 50e-6
    r[f"ws_{n}_ms"] = f"≈ {num(t * 1e3, 2)} ms"
    r[f"ws_{n}_fps"] = f"≈ {num(1 / t, 0)} imágenes/s"
    r[f"ws_{n}_ram"] = f"{num(n * 24 * 4, 0)} B"
r["ws_8_us"] = f"{num(8 * 24 * bit * 1e6, 0)} µs"
r["ws_simb_led"] = f"{24 * 4} B"
r["ws_leds_48"] = f"{48 // 24}"
r["ws_leds_64"] = f"≈ {num(64 / 24, 1)}"
for vdd in (5.0, 4.5):
    r[f"vih_{int(vdd * 10)}"] = f"{num(0.7 * vdd, 2)} V"
# 10 MHz (tick de 100 ns): ticks para los tiempos nominales
for nombre, t in (("t0h", T0H), ("t0l", T0L), ("t1h", T1H), ("t1l", T1L)):
    r[f"ticks10_{nombre}"] = num(t / 100e-9, 1)

# ---- NEC
CAB, REP = (9000e-6, 4500e-6), (9000e-6, 2250e-6)
RAF, S0, S1 = 560e-6, 560e-6, 1690e-6
trama = CAB[0] + CAB[1] + 16 * (RAF + S0) + 16 * (RAF + S1) + RAF
r["nec_trama_ms"] = f"≈ {num(trama * 1e3, 1)} ms"
r["nec_bit0_ms"] = f"{num((RAF + S0) * 1e3, 2)} ms"
r["nec_bit1_ms"] = f"{num((RAF + S1) * 1e3, 2)} ms"
r["nec_rep_ms"] = f"≈ {num((REP[0] + REP[1] + RAF) * 1e3, 2)} ms"
r["nec_bps"] = f"≈ {num(32 / trama, 0)} bit/s"
r["nec_simbolos"] = "34"
r["nec_cab_ms"] = f"{num((CAB[0] + CAB[1]) * 1e3, 1)} ms"
r["la_periodo"] = f"≈ {num(1 / 24e6 * 1e9, 1)} ns"
r["la_muestras"] = f"≈ {num(0.375e-6 * 24e6, 0)}"
P = 1 / 38e3
r["port_periodo"] = f"≈ {num(P * 1e6, 1)} µs"
r["port_on"] = f"≈ {num(P * 0.33 * 1e6, 1)} µs"
r["port_ciclos"] = f"≈ {num(RAF / P, 0)}"
r["nec_margen_rel"] = f"≈ {num(200 / 560 * 100, 0)} %"
# repeticiones en 1 s con un código cada 110 ms (SB-Projects)
r["nec_rep_1s"] = f"{math.floor((1.0 - 0.110) / 0.110)}"

# ---- medida de anchuras (16c): resolución relativa
r["res_100us"] = f"{num(125e-9 / 100e-6 * 100, 3)} %"

# ---- ejercicio de diseño: medir de 1 µs a 20 ms con un solo canal
f_max = MAX_TICKS / 20e-3
r["dis_fmax"] = f"≈ {num(f_max / 1e6, 2)} MHz"
r["dis_div80"] = f"{math.ceil(80e6 / f_max)}"
r["dis_f80"] = f"≈ {num(80e6 / math.ceil(80e6 / f_max) / 1e6, 2)} MHz"
r["dis_tick80"] = f"≈ {num(math.ceil(80e6 / f_max) / 80e6 * 1e9, 0)} ns"
r["dis_div32"] = f"{math.ceil(32e6 / f_max)}"
r["dis_f32"] = f"{num(32e6 / math.ceil(32e6 / f_max) / 1e6, 2)} MHz"
r["dis_1us_ticks"] = "≈ " + num(1e-6 * 80e6 / math.ceil(80e6 / f_max), 1)

# ---- ejercicio del LED infrarrojo (datos supuestos en el enunciado):
# 5 V, VF = 1,3 V, VCE(sat) = 0,2 V, 100 mA de pico
R = (5.0 - 1.3 - 0.2) / 0.100
r["ir_r"] = f"{num(R, 0)} Ω"
r["ir_p_pico"] = f"{num(0.100 ** 2 * R, 2)} W"
r["ir_i_rafaga"] = f"≈ {num(100 * 0.33, 0)} mA"
# fracción de una trama NEC con la portadora encendida
rafagas = CAB[0] + 33 * RAF
r["ir_frac_trama"] = f"≈ {num(rafagas / trama * 100, 0)} %"
r["ir_i_trama"] = f"≈ {num(100 * 0.33 * rafagas / trama, 1)} mA"
# NEC con margen de ±200 µs y con ±25 %
for nombre, us in (("cero", 560), ("uno", 1690), ("cab", 4500),
                   ("rep", 2250)):
    r[f"m200_{nombre}"] = f"{num(us - 200, 0)}-{num(us + 200, 0)} µs"
    r[f"m25_{nombre}"] = f"{num(us * 0.75, 0)}-{num(us * 1.25, 0)} µs"
# ejercicio 7: 103,250 µs medidos con ticks de 125 ns
r["e7_ticks"] = num(103.250e-6 / 125e-9, 0)
r["e7_err"] = f"{num(103.250 - 100, 3)} µs"
# ejercicio 2: redondeo a ticks de 100 ns y error resultante
for nombre, t_ in (("t0h", T0H), ("t0l", T0L), ("t1h", T1H), ("t1l", T1L)):
    n = round(t_ / 100e-9 + 1e-9)
    r[f"e2_{nombre}"] = f"{n} ticks = {num(n * 100, 0)} ns"

print(json.dumps(r, ensure_ascii=False))
