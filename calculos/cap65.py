"""Capítulo 65 (audio en el ESP32): latencia, presupuesto de CPU,
ecualizador, efectos, dinámica, análisis y caudales.

Imprime un único JSON {clave: texto ya formateado} para el maquetador.
Fuentes de los datos que no son cálculos:
  - INMP441 (DS-INMP441 rev. 1.1): fs de 7,8 a 50 kHz (SCK = 64·fs,
    de 0,5 a 3,2 MHz), sensibilidad −26 dBFS a 94 dB SPL, ruido
    equivalente a la entrada 33 dBA SPL, máximo 120 dB SPL de pico,
    respuesta plana de 60 Hz a 15 kHz.
  - MAX98357A/B: fs admitidas 8, 16, 32, 44,1, 48, 88,2 y 96 kHz.
  - ESP-DSP, página de rendimiento: dsps_biquad_f32, 17 442 ciclos por
    1024 muestras en el ESP32 (-O2).
  - UIT-T Q.23: frecuencias DTMF; el emisor, dentro de ±1,8 %.
  - I2SClass del núcleo 3.3.13 (ESP_I2S.cpp): 6 búferes de 240 tramas.
Hipótesis: latencia = llenar un bloque + la cola de salida llena + el
cálculo; se desprecian los retardos internos del micrófono y del
amplificador, que sus hojas de datos no dan en esta forma.
"""
import json
import math
import sys
from pathlib import Path

import numpy as np
from scipy import signal

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "python"))
from dsp import analisis, diseno, efectos, ponderacion  # noqa: E402


def num(x, dec=1):
    s = f"{x:,.{dec}f}".replace(",", " ").replace(".", ",")
    return s.replace("-", "−")              # signo menos tipográfico


r = {}
FS = 48000
# ------------------------------------------------ latencia
B, D, T = 128, 3, 128
r["bloque_ms"] = f"{num(B / FS * 1000, 2)} ms"
r["lat_65a_ms"] = f"≈ {num((B + D * T + B) / FS * 1000, 1)} ms"
r["lat_65a_muestras"] = num(B + D * T + B, 0)
r["lat_i2sclass_ms"] = f"≈ {num((240 + 6 * 240 + 240) / FS * 1000, 0)} ms"
r["lat_16k_512"] = f"≈ {num((512 + 4 * 512 + 512) / 16000 * 1000, 0)} ms"
r["sonido_m_por_ms"] = num(343 / 1000, 2)
r["dist_lat_65a"] = f"≈ {num(343 * (B + D * T + B) / FS, 1)} m"
r["sck_48k"] = f"{num(64 * 48000 / 1e6, 3)} MHz"
r["sck_16k"] = f"{num(64 * 16000 / 1e6, 3)} MHz"

# ------------------------------------------------ CPU
r["presu_48k"] = num(240e6 / FS, 0)
r["presu_bloque"] = num(240e6 / FS * B, 0)
bq = 17442 / 1024
r["bq_ciclos"] = num(bq, 1)
r["eq10_ciclos"] = num(12 * bq, 0)          # 10 bandas + PA + notch
r["eq10_carga"] = f"≈ {num(100 * 12 * bq / (240e6 / FS), 1)} %"
r["fir256_ciclos"] = num(1078691 / 1024, 0)
r["fir256_carga"] = f"≈ {num(100 * 1078691 / 1024 / (240e6 / FS), 0)} %"

# ------------------------------------------------ ecualizador
r["q_octava"] = num(diseno.q_de_octavas(1), 3)
r["q_dos"] = num(diseno.q_de_octavas(2), 3)
c10 = diseno.centros_ecualizador(10)
r["eq_f_min"] = f"{num(c10[0], 2)} Hz"
r["eq_f_max"] = f"{num(c10[-1] / 1000, 0)} kHz"
r["eq_w0_max"] = num(2 * math.pi * c10[-1] / FS, 3)
# ganancia de la banda vecina cuando una sube 12 dB
s = diseno.biquad_rbj("peaking", 1000, FS, diseno.q_de_octavas(1), 12)
_, h = signal.sosfreqz(s[None, :], worN=[500.0, 2000.0], fs=FS)
r["eq_vecina_db"] = f"{num(20 * math.log10(abs(h[0])), 1)} dB"
# paso alto de 80 Hz y notch
pa = diseno.biquad_rbj("paso_alto", 80, FS, 0.7071)
_, h = signal.sosfreqz(pa[None, :], worN=[20.0, 50.0, 200.0], fs=FS)
for f, v in zip((20, 50, 200), h):
    r[f"pa_{f}"] = f"{num(20 * math.log10(abs(v)), 1)} dB"
r["notch_ancho"] = f"{num(50 / 30, 2)} Hz"
nt = diseno.biquad_rbj("notch", 50, FS, 30)
x = np.sin(2 * np.pi * 50 * np.arange(3 * FS) / FS)
y = signal.sosfilt(nt[None, :], x)
idx = np.max(np.nonzero(np.abs(y) > 0.01)[0])
r["notch_asienta"] = f"≈ {num(idx / FS, 2)} s"
_, h = signal.sosfreqz(nt[None, :], worN=[49.0, 51.0, 100.0], fs=FS)
r["notch_49"] = f"{num(20 * math.log10(abs(h[0])), 1)} dB"
r["notch_100"] = f"{num(20 * math.log10(abs(h[2])), 2)} dB"
r["notch_radio"] = num(math.sqrt(nt[5]), 6)

# ------------------------------------------------ efectos
r["eco_muestras"] = num(0.35 * FS, 0)
r["eco_kb"] = f"{num(0.35 * FS * 4 / 1000, 1)} kB"
r["eco_1s_kb"] = f"{num(FS * 4 / 1000, 0)} kB"
r["eco_atenua"] = f"{num(20 * math.log10(0.4), 1)} dB"
d = [1427, 1783, 1973, 2099, 241, 83]
for k in range(4):
    r[f"sch_ms_{k}"] = num(d[k] / FS * 1000, 1)
    r[f"sch_g_{k}"] = num(efectos.peine_g(d[k], 1.5, FS), 4)
r["sch_pt_ms_0"] = num(d[4] / FS * 1000, 2)
r["sch_pt_ms_1"] = num(d[5] / FS * 1000, 2)
r["sch_ecos_s"] = num(sum(FS / x for x in d[:4]), 0)
r["sch_kb"] = f"{num(sum(d) * 4 / 1000, 1)} kB"
imp = np.zeros(int(2.0 * FS))
imp[0] = 1
r["sch_t60_medido"] = f"{num(efectos.t60_medido(efectos.schroeder(imp, FS, 1.5, d), FS), 2)} s"
r["trem_min_db"] = f"{num(20 * math.log10(1 - 0.6), 1)} dB"
# recorte suave de un seno de amplitud 1: 1,125·sen + 0,125·sen 3
r["rs_h1"] = num(1.125, 3)
r["rs_h3"] = num(0.125, 3)
r["rs_h3_db"] = f"{num(20 * math.log10(0.125 / 1.125), 1)} dB"
n = 4800
t = np.arange(n) / FS
for nom, y in (("suave", efectos.recorte_suave(1.5 * np.sin(2 * np.pi * 1000 * t))),
               ("duro", np.clip(1.5 * np.sin(2 * np.pi * 1000 * t), -1, 1))):
    Y = np.abs(np.fft.rfft(y)) / (n / 2)
    h1 = Y[100]
    thd = math.sqrt(sum(Y[100 * k] ** 2 for k in range(2, 24))) / h1
    r[f"thd_{nom}"] = f"{num(100 * thd, 1)} %"
r["dist_ganancia"] = f"{num(20 * math.log10(8), 1)} dB"

# ------------------------------------------------ dinámica
r["comp_ej_entrada"] = "−10 dBFS"
r["comp_ej_salida"] = f"{num(float(efectos.curva_compresor(-10, -30, 4, 6)), 1)} dBFS"
r["comp_ej_recup"] = f"{num(float(efectos.curva_compresor(-10, -30, 4, 6)) + 12, 1)} dBFS"
r["comp_codo_centro"] = f"{num(float(efectos.curva_compresor(-30, -30, 4, 6)), 2)} dBFS"
r["tau_5ms_coef"] = num(efectos.coef_tiempo(0.005, FS), 6)
r["t_10_90_5ms"] = f"{num(0.005 * math.log(9) * 1000, 1)} ms"
r["cag_subida"] = f"{num(0.05 / (B / FS), 1)} dB/s"
r["cag_bajada"] = f"{num(0.2 / (B / FS), 1)} dB/s"

# ------------------------------------------------ análisis
r["fft_res"] = f"{num(FS / 1024, 2)} Hz"
r["fft_ms"] = f"{num(1024 / FS * 1000, 1)} ms"
r["banda_ratio"] = num(400 ** (1 / 32), 3)
r["banda_octavas"] = num(math.log2(400) / 32, 2)
r["banda_1_hz"] = f"{num(50 * 400 ** (1 / 32) - 50, 1)} Hz"
r["hann_enbw_db"] = f"{num(10 * math.log10(1.5), 2)} dB"
r["ws_bytes_s"] = num((32 + 2) * 20, 0)
r["udp_carga"] = num(8 + 256 * 2, 0)
r["udp_ms"] = f"{num(256 / 16000 * 1000, 0)} ms"
r["udp_vuelta"] = f"≈ {num(65536 * 256 / 16000 / 60, 0)} min"
r["arm25_alias"] = f"{num(48 - 25, 0)} kHz"
r["udp_kbs"] = f"{num((8 + 512) * 16000 / 256 / 1000, 1)} kB/s"
r["udp_kbits_ip"] = f"{num((8 + 512 + 28) * 8 * 16000 / 256 / 1000, 0)} kbit/s"
r["wav_kbs"] = f"{num(16000 * 2 / 1000, 0)} kB/s"
r["wav_10s"] = f"{num(16000 * 2 * 10 / 1000 + 0.044, 3)} kB"
# sonómetro
r["spl_off"] = f"{94 + 26} dB"
r["spl_suelo"] = "33 dB(A)"
r["spl_techo"] = "120 dB"
r["rango_sonometro"] = f"{120 - 33} dB"
for f in (100, 1000, 4000, 8000, 12500, 16000):
    r[f"a_{f}"] = f"{num(float(ponderacion.a_analitica([f])[0]), 1)} dB"
    r[f"a_err_{f}"] = f"{num(float(ponderacion.error_digital(FS, [f])[0]), 2)} dB"
# DTMF
r["dtmf_fs"] = "8 kHz"
r["dtmf_n"] = "205"
r["dtmf_ms"] = f"{num(205 / 8000 * 1000, 1)} ms"
r["dtmf_cajon"] = f"{num(8000 / 205, 1)} Hz"
r["dtmf_sep_min"] = f"{770 - 697} Hz"
r["dtmf_tol_1633"] = f"{num(1633 * 0.018, 1)} Hz"
r["goertzel_mult"] = num(205 * 8, 0)
r["fft256_mult"] = num(256 / 2 * 8 * 4, 0)
k18 = 697 * 205 / 8000
r["dtmf_k_697"] = num(k18, 2)
# afinador
fs_a = 12000
r["af_fs"] = "12 kHz"
r["af_ms"] = f"{num(1024 / fs_a * 1000, 0)} ms"
r["af_tmin"] = str(int(fs_a / 1000))
r["af_tmax"] = str(int(fs_a / 70) + 1)
r["af_lag_440"] = num(fs_a / 440, 2)
r["af_paso_440"] = f"{num(fs_a / 27 - fs_a / 28, 1)} Hz"
r["af_cents_hz_440"] = num(1200 / math.log(2) / 440, 2)
r["af_mac"] = num((int(fs_a / 70) + 1 - int(fs_a / 1000)) * 1024 * 3, 0)
# media de 4 como diezmado: atenuación a 3 kHz (cero) y en 2 kHz
for m, fd in ((4, 2000), (6, 2000), (3, 4000)):
    _, h = signal.freqz(np.ones(m) / m, worN=[fd], fs=FS)
    r[f"media{m}_{fd}"] = f"{num(20 * math.log10(abs(h[0])), 1)} dB"
# voz
r["vad_ms"] = f"{num(160 / 16000 * 1000, 0)} ms"
r["zcr_200"] = num(2 * 200 / 16000, 3)
r["zcr_blanco"] = "0,5"
# ------------------------------------------------ ejercicios
r["e1_bloque"] = f"{num(256 / 44100 * 1000, 2)} ms"
r["e1_lat"] = f"{num((256 + 4 * 256 + 256) / 44100 * 1000, 1)} ms"
r["e1_m"] = f"{num(343 * (256 + 4 * 256 + 256) / 44100, 1)} m"
r["e2_ciclos"] = num(240e6 / 48000, 0)
r["e2_biquads"] = num(math.floor(0.5 * 240e6 / 48000 / 17), 0)
q3 = 2 ** (1 / 6) / (2 ** (1 / 3) - 1)
r["e3_q"] = num(q3, 2)
r["e3_oct"] = num(math.log2(1000), 2)
r["e3_bandas"] = str(math.ceil(3 * math.log2(1000)))
r["e4_A2"] = num(10 ** (6 / 20), 3)
r["e5_db"] = f"{num(20 * math.log10((1 / 12) / 0.75), 1)} dB"
w = np.zeros(14)
y6 = np.zeros(11)
x = np.zeros(11)
x[0] = 1
for n in range(11):
    w[n] = x[n] + (0.5 * w[n - 3] if n >= 3 else 0)
    y6[n] = x[n] + (w[n - 3] if n >= 3 else 0)
r["e6_y"] = "; ".join(num(v, 2) for v in y6)
r["e7_f32"] = f"{num(0.8 * 48000 * 4 / 1000, 1)} kB"
r["e7_q15"] = f"{num(0.8 * 48000 * 2 / 1000, 1)} kB"
g8 = efectos.peine_g(int(0.05 * 48000), 2.0, 48000)
r["e8_g"] = num(g8, 4)
r["e8_vueltas"] = num(2.0 / 0.05, 0)
r["e8_db"] = f"{num(20 * math.log10(g8), 2)} dB"
for xin in (-30, -24, -12, 0):
    v = float(efectos.curva_compresor(xin, -24, 3, 1e-9))
    r[f"e9_{abs(xin)}"] = f"{num(v, 1)} dBFS"
r["e9_recup"] = f"{num(-float(efectos.curva_compresor(0, -24, 3, 1e-9)), 0)} dB"
a11 = efectos.coef_tiempo(0.010, 48000)
r["e11_a"] = num(a11, 6)
r["e11_1090"] = f"{num(0.010 * math.log(9) * 1000, 1)} ms"
r["e11_tau16"] = f"{num(-1 / (16000 * math.log(a11)) * 1000, 0)} ms"
r["e12_k"] = num(941 * 205 / 8000, 2)
r["e12_c"] = num(2 * math.cos(2 * math.pi * 941 / 8000), 4)
r["e12_mult"] = num(8 * 205, 0)
r["e13_dbfs"] = f"{num(10 * math.log10(2e-6), 1)} dBFS"
r["e13_dba"] = f"{num(10 * math.log10(2e-6) + 120, 1)} dB(A)"
r["e13_min"] = num(10 * math.log10(2e-6) + 117, 1)
r["e13_max"] = num(10 * math.log10(2e-6) + 123, 1)
a_, b_, c_ = 0.80, 0.95, 0.90
d14 = 0.5 * (a_ - c_) / (a_ - 2 * b_ + c_)
f14 = 12000 / (27 + d14)
r["e14_den"] = num(a_ - 2 * b_ + c_, 2)
r["e14_d"] = num(d14, 2)
r["e14_t"] = num(27 + d14, 2)
r["e14_f"] = f"{num(f14, 2)} Hz"
r["e14_cents"] = f"{num(1200 * math.log2(f14 / 440), 1)}"
r["e14_sin"] = f"{num(12000 / 27, 1)} Hz"
r["e14_sin_c"] = num(1200 * math.log2(12000 / 27 / 440), 0)
r["e15_ps"] = num(16000 / 256, 1)
r["e15_perd"] = str((3 - 65534) & 0xFFFF)
r["e15_hueco2"] = num((65530 - 10) & 0xFFFF, 0)

print(json.dumps(r, ensure_ascii=False))
