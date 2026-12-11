"""Capítulo 64 (procesado digital de señal): muestreo, cuantificación,
ventanas, FIR, IIR, coma fija y ciclos.

Imprime un único JSON {clave: texto ya formateado} para el maquetador.
Los diseños salen del paquete repo/python/dsp (SciPy 1.15).
Fuentes de los datos que no son cálculos:
  - ESP-DSP, página de rendimiento (docs.espressif.com/projects/esp-dsp,
    «esp-dsp-benchmarks»): dsps_biquad_f32 con 1024 muestras, 17 442
    ciclos en el ESP32 y 17 552 en el S3 (-O2); dsps_fir_f32 con 1024
    muestras y 256 coeficientes, 1 078 691 y 443 671 ciclos (-O2).
  - Frecuencias máximas de CPU: variantes.json (240 MHz ESP32 y S3).
  - HX711 (hoja de datos de Avia): 10 u 80 muestras/s según RATE.
Hipótesis: ruido de cuantificación uniforme e independiente de la
señal (entrada «ocupada»), seno a fondo de escala.
"""
import json
import math
import sys
from pathlib import Path

import numpy as np
from scipy import signal

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "python"))
from dsp import diseno  # noqa: E402


def num(x, dec=1):
    s = f"{x:,.{dec}f}".replace(",", " ").replace(".", ",")
    return s.replace("-", "−")              # signo menos tipográfico


r = {}
# ------------------------------------------------ cuantificación
for n in (8, 12, 16, 24):
    r[f"snr_{n}"] = f"≈ {num(6.02 * n + 1.76, 1)} dB"
r["snr_exacta_16"] = num(10 * math.log10(1.5 * 2 ** 32), 2)
r["paso_q15"] = "3,05·10⁻⁵"
assert abs(2 ** -15 - 3.0518e-5) < 1e-8
# sobremuestreo: cada factor 4 = un bit con ruido blanco
r["osr_4"] = f"{num(10 * math.log10(4), 2)} dB"
r["osr_64"] = f"{num(10 * math.log10(64), 1)} dB"

# ------------------------------------------------ aliasing


def pliega(f, fs):
    m = f % fs
    return min(m, fs - m)


for f in (600, 900, 1100, 1950):
    r[f"alias_{f}"] = f"{num(pliega(f, 1000), 0)} Hz"
r["alias_hx711_50"] = f"{num(pliega(50, 80), 0)} Hz"
r["alias_hx711_60"] = f"{num(pliega(60, 80), 0)} Hz"
r["alias_hx711_10sps"] = f"{num(pliega(50, 10), 0)} Hz"
# RC de 10 kΩ y 100 nF del proyecto 64c
fc_rc = 1 / (2 * math.pi * 10e3 * 100e-9)
r["rc_fc"] = f"≈ {num(fc_rc, 0)} Hz"
for f in (500, 900):
    at = -10 * math.log10(1 + (f / fc_rc) ** 2)
    r[f"rc_at_{f}"] = f"{num(at, 1)} dB"
# orden de un Butterworth analógico: 60 dB entre 100 y 500 Hz
n_aa = math.ceil(60 / (20 * math.log10(500 / 100)))
r["aa_orden"] = str(n_aa)

# ------------------------------------------------ DFT y FFT
N = 1024
r["dft_mult"] = num(N * N, 0)
r["fft_mult"] = num(N / 2 * math.log2(N), 0)
r["fft_ventaja"] = num(N * N / (N / 2 * math.log2(N)), 0)
r["res_48k_1024"] = f"{num(48000 / 1024, 2)} Hz"
r["dur_48k_1024"] = f"{num(1024 / 48000 * 1000, 1)} ms"

# ventanas: lóbulo principal, lóbulo lateral, ENBW y pérdida en festón
M = 64
ventanas = {"rect": np.ones(M), "hann": signal.windows.hann(M, False),
            "hamming": signal.windows.hamming(M, False),
            "blackman": signal.windows.blackman(M, False)}
for nom, w in ventanas.items():
    W = np.abs(np.fft.fft(w, M * 64))
    W /= W[0]
    db = 20 * np.log10(W[:M * 32] + 1e-15)
    i = 1
    while db[i + 1] < db[i]:      # baja hasta el primer cero
        i += 1
    lateral = db[i:M * 32].max()
    enbw = M * np.sum(w ** 2) / np.sum(w) ** 2
    festón = -20 * np.log10(abs(np.sum(w * np.exp(-1j * np.pi *
                                                     np.arange(M) / M)))
                            / np.sum(w))
    r[f"v_{nom}_lateral"] = f"{num(lateral, 1)} dB"
    r[f"v_{nom}_lobulo"] = f"{num(2 * i / 64, 1)}"
    r[f"v_{nom}_enbw"] = num(enbw, 2)
    r[f"v_{nom}_feston"] = f"{num(festón, 2)} dB"
    r[f"v_{nom}_ganancia"] = num(np.mean(w), 2)
r["hann_enbw_db"] = f"{num(10 * math.log10(1.5), 2)} dB"

# ------------------------------------------------ FIR: la especificación
FS, FP, FSB, RP, AS = 16000, 3000, 4000, 0.1, 60
n_k, beta = diseno.kaiser_orden(AS, FSB - FP, FS)
r["kaiser_n"] = str(n_k)
r["kaiser_beta"] = num(beta, 2)
r["kaiser_formula"] = num((AS - 7.95) / (2.285 * 2 * math.pi
                                         * (FSB - FP) / FS) + 1, 1)
h_k = diseno.fir_kaiser(AS, FP, FSB, FS)
rk, ak = diseno.rizados(h_k, FP, FSB, FS)
r["kaiser_real_n"] = str(len(h_k))
r["kaiser_real_at"] = f"{num(ak, 1)} dB"
n_r, h_r = diseno.minimo_remez(FP, FSB, FS, RP, AS)
rr, ar = diseno.rizados(h_r, FP, FSB, FS)
r["remez_n"] = str(n_r)
r["remez_rizado"] = f"{num(rr, 3)} dB"
r["remez_at"] = f"{num(ar, 1)} dB"
r["remez_retardo_m"] = num((n_r - 1) / 2, 0)
r["remez_retardo_ms"] = f"{num((n_r - 1) / 2 / FS * 1000, 2)} ms"
r["remez_mac_s"] = num(n_r * FS, 0)
for nom in ("hamming", "blackman"):
    n_v, _ = diseno.minimo_ventana(FP, FSB, FS, RP, AS, nom)
    r[f"{nom}_n"] = str(n_v)
# Q15: coeficientes cuantificados
hq = diseno.a_q15(h_r)
_, aq = diseno.rizados(hq / 32768.0, FP, FSB, FS)
r["remez_q15_at"] = f"{num(aq, 1)} dB"
r["remez_q15_sumdh"] = num(np.sum(np.abs(hq / 32768 - h_r)) * 32768, 1)
r["remez_bytes_f32"] = num(4 * n_r + 8 * n_r, 0)
r["remez_bytes_q15"] = num(2 * n_r + 4 * n_r, 0)
# la especificación con transición la mitad de ancha
n_r2, _ = diseno.minimo_remez(FP, 3500, FS, RP, AS)
r["remez_n_mitad"] = str(n_r2)

# ------------------------------------------------ IIR
nb = diseno.orden_butter(FP, FSB, FS, RP, AS)
nc = diseno.orden_cheby1(FP, FSB, FS, RP, AS)
ne = signal.ellipord(FP, FSB, RP, AS, fs=FS)[0]
r["butter_n"] = str(nb)
r["cheby_n"] = str(nc)
r["elip_n"] = str(ne)
r["cheby_secc"] = str(math.ceil(nc / 2))
r["cheby_mult"] = str(5 * math.ceil(nc / 2))
r["elip_mult"] = str(5 * math.ceil(ne / 2))
r["fir_iir_ratio"] = num(n_r / (5 * math.ceil(ne / 2)), 1)
r["wp_warp"] = num(math.tan(math.pi * FP / FS), 4)
r["ws_warp"] = num(math.tan(math.pi * FSB / FS), 4)
# retardo de grupo del elíptico en la banda de paso
z, p, k = signal.ellip(ne, RP, AS, FP, fs=FS, output="zpk")
f = np.linspace(10, FP, 300)
_, gd = signal.group_delay(signal.zpk2tf(z, p, k), w=f, fs=FS)
r["elip_gd_min"] = num(gd.min(), 1)
r["elip_gd_max"] = num(gd.max(), 1)

# forma directa frente a SOS al cuantificar: Chebyshev I de orden 10,
# 0,1 dB, corte a 200 Hz con fs = 16 kHz (polos muy cerca de z = 1)
b, a = signal.cheby1(10, 0.1, 200, fs=FS)
p_ex = signal.cheby1(10, 0.1, 200, fs=FS, output="zpk")[1]
r["df_polo"] = num(np.max(np.abs(p_ex)), 4)
r["df_a_max"] = num(np.max(np.abs(a)), 0)
a32 = a.astype(np.float32).astype(float)
r["df_f32_polo"] = num(np.max(np.abs(np.roots(a32))), 2)
esc = 2 ** math.ceil(math.log2(np.max(np.abs(a))))
a24 = np.round(a / esc * 2 ** 23) / 2 ** 23 * esc
r["df_q24_polo"] = num(np.max(np.abs(np.roots(a24))), 2)
sos_c = diseno.iir_sos("cheby1", 10, 200, FS, rizado_db=0.1)
_, pq = diseno.polos_ceros(diseno.sos_de_q14(diseno.a_q14(sos_c)))
r["sos_q14_polo"] = num(np.max(np.abs(pq)), 4)

# ciclo límite: resonador r = 0,99, θ = 2π·0,05
rr_, th = 0.99, 2 * math.pi * 0.05
a1, a2 = -2 * rr_ * math.cos(th), rr_ ** 2
r["cl_a1"] = num(a1, 4)
r["cl_a2"] = num(a2, 4)
r["cl_amp"] = str(diseno.ciclo_limite(a1, a2))
r["cl_amp_cero"] = str(diseno.ciclo_limite(a1, a2, redondeo="cero"))

# cota de error de la cascada Q14 de 64a
q = diseno.a_q14(diseno.iir_sos("butter", 4, 3500, FS))
r["cota_q14_butter"] = num(diseno.cota_error_sos_q14(q), 2)
qc = diseno.a_q14(diseno.iir_sos("cheby1", 4, 3500, FS, rizado_db=0.5))
r["cota_q14_cheby"] = num(diseno.cota_error_sos_q14(qc), 2)

# biquad peaking del ejemplo: 1 kHz, +6 dB, Q = 1,41, 48 kHz
c = diseno.biquad_rbj("peaking", 1000, 48000, 1.41, 6)
for nom, v in zip(("b0", "b1", "b2", "a1", "a2"), c[[0, 1, 2, 4, 5]]):
    r[f"pk_{nom}"] = num(v, 6)
r["pk_A"] = num(10 ** (6 / 40), 4)
r["pk_w0"] = num(2 * math.pi * 1000 / 48000, 5)
r["pk_alfa"] = num(math.sin(2 * math.pi * 1000 / 48000) / (2 * 1.41), 5)
r["q_octava"] = num(diseno.q_de_octavas(1), 3)
r["q_dos_octavas"] = num(diseno.q_de_octavas(2), 3)

# notch de la red en Q14 a 48 kHz y a 1 kHz
for fs_n in (48000, 1000):
    s = diseno.biquad_rbj("notch", 50, fs_n, 30)[None, :]
    zq, _ = diseno.polos_ceros(diseno.sos_de_q14(diseno.a_q14(s)))
    r[f"notch_q14_{fs_n}"] = f"{num(abs(np.angle(zq[0])) * fs_n / (2 * math.pi), 1)} Hz"

# ------------------------------------------------ ciclos y ESP-DSP
bench = {"esp32": (17442, 1078691), "s3": (17552, 443671)}
for v, (bq, fir) in bench.items():
    r[f"bq_{v}"] = num(bq / 1024, 1)
    r[f"fir_{v}"] = num(fir / 1024, 0)
    r[f"fir_tap_{v}"] = num(fir / 1024 / 256, 2)
r["fir_s3_ventaja"] = num(1078691 / 443671, 2)
r["presu_48k"] = num(240e6 / 48000, 0)
r["presu_16k"] = num(240e6 / 16000, 0)
r["presu_h2_16k"] = num(96e6 / 16000, 0)
r["fir48_esp32_teo"] = num(48 * 1078691 / 1024 / 256, 0)
r["fir48_s3_teo"] = num(48 * 443671 / 1024 / 256, 0)
r["fir48_carga_esp32_16k"] = f"{num(100 * 48 * 1078691 / 1024 / 256 / (240e6 / 16000), 1)} %"
r["fft1024_teo"] = num(1024 / 2 * 10 * 4, 0)

# ------------------------------------------------ 64d y 64e
fs_hx = 80
pb = diseno.iir_sos("butter", 4, 3, fs_hx)
_, h = signal.sosfreqz(pb, worN=[5.0, 7.0], fs=fs_hx)
r["hx_at_5"] = f"{num(20 * math.log10(abs(h[0])), 1)} dB"
r["hx_at_7"] = f"{num(20 * math.log10(abs(h[1])), 1)} dB"
r["hx_nyq_10"] = "5 Hz"
r["hx_notch_ancho"] = f"{num(30 / 5, 0)} Hz"
nt = diseno.biquad_rbj("notch", 30, fs_hx, 5)[None, :]
imp = np.zeros(400)
imp[0] = 1
y = signal.sosfilt(nt, np.sin(2 * np.pi * 30 * np.arange(400) / fs_hx))
idx = np.max(np.nonzero(np.abs(y) > 0.01)[0])
r["hx_notch_asienta_ms"] = f"{num(idx / fs_hx * 1000, 0)} ms"
# 64e: retardos y ruido
r["media16_retardo"] = f"{num(7.5, 1)} ms"
r["fir41_retardo"] = f"{num(20, 0)} ms"
s_ac = diseno.iir_sos("butter", 2, 15, 1000)
_, gd = signal.group_delay(signal.sos2tf(s_ac), w=[0.5], fs=1000)
r["butter15_retardo"] = f"{num(gd[0], 1)} ms"
h41 = diseno.fir_ventana(41, 15, 1000, "hamming")
r["ruido_media16"] = f"{num(20 * math.log10(1 / 4), 1)} dB"
r["ruido_fir41"] = f"{num(20 * math.log10(math.sqrt(np.sum(h41 ** 2))), 1)} dB"
imp = np.zeros(5000)
imp[0] = 1
hb = signal.sosfilt(s_ac, imp)
r["ruido_butter15"] = f"{num(20 * math.log10(math.sqrt(np.sum(hb ** 2))), 1)} dB"

# ventana rectangular en el diseño: atenuación mínima (Gibbs)
hb = diseno.fir_ventana(201, 2000, 16000, "boxcar")   # fs/N = 80 Hz
_, ab = diseno.rizados(hb, 1940, 2060, 16000)   # primer lóbulo
r["rect_aten"] = f"≈ {num(ab, 0)} dB"
r["exp_polo"] = num(1 - 1 / 16, 4)
r["exp_mitad"] = f"≈ {num(math.log(2) / -math.log(1 - 1 / 16), 1)}"
b1n = -2 * math.cos(2 * math.pi * 50 / 48000)
r["notch_b1"] = num(b1n, 6)
c48 = diseno.biquad_rbj("notch", 50, 48000, 30)
r["notch_b1_q14"] = num(int(diseno.a_q14(c48[None, :])[0, 1]), 0)

# ------------------------------------------------ ejercicios
for f in (1500, 2100, 3900):
    r[f"e1_{f}"] = f"{num(pliega(f, 2000), 0)} Hz"
r["e1_fsmin"] = f"{num(2 * 3.9, 1)} kHz"
r["e3_10"] = f"{num(6.02 * 10 + 1.76, 2)} dB"
r["e3_cuarto"] = f"{num(6.02 * 10 + 1.76 + 20 * math.log10(0.25), 2)} dB"
r["e3_menos"] = f"{num(20 * math.log10(0.25), 2)} dB"
r["e4_res"] = f"{num(44100 / 2048, 2)} Hz"
r["e4_dur"] = f"{num(2048 / 44100 * 1000, 1)} ms"
r["e4_paso"] = f"{num(44100 / 8192, 2)} Hz"
r["e5_hann"] = num(0.5 * 1024 / 2 * 0.5, 0)
r["e5_rect"] = num(0.5 * 1024 / 2, 0)
y = signal.lfilter([0.5, 0.5], [1], [1, 1, 1, -1, -1, -1])
r["e6_y"] = "; ".join(num(v, 1) for v in y)
y = signal.lfilter([1], [1, -0.8], [1, 0, 0, 0, 0])
r["e7_y"] = "; ".join(num(v, 4) for v in y)
r["e7_dc"] = num(1 / (1 - 0.8), 0)
r["e8_m"] = "50"
r["e8_ms"] = f"{num(50 / 8000 * 1000, 2)} ms"
dw = 2 * math.pi * 2000 / 48000
n9 = (80 - 7.95) / (2.285 * dw)
r["e9_dw"] = num(dw, 4)
r["e9_nm1"] = num(n9, 1)
r["e9_n"] = str(signal.kaiserord(80, 2000 / 24000)[0])
r["e9_beta"] = num(signal.kaiser_beta(80), 3)
n9i = signal.kaiserord(80, 2000 / 24000)[0]
r["e9_mac"] = num(n9i * 48000 / 1e6, 2) + " millones"
r["e9_carga"] = f"{num(100 * n9i * 4.11 * 48000 / 240e6, 1)} %"
wp, ws = math.tan(math.pi * 1000 / 16000), math.tan(math.pi * 2000 / 16000)
ep, es = 10 ** 0.1 - 1, 10 ** 4 - 1
r["e10_wp"] = num(wp, 4)
r["e10_ws"] = num(ws, 4)
r["e10_ep"] = num(ep, 4)
r["e10_es"] = num(es, 0)
r["e10_nreal"] = num(math.log10(es / ep) / (2 * math.log10(ws / wp)), 2)
r["e10_n"] = str(diseno.orden_butter(1000, 2000, 16000, 1, 40))
r["e10_sec"] = str(math.ceil(diseno.orden_butter(1000, 2000, 16000, 1,
                                                  40) / 2))
r["e10_mult"] = str(5 * math.ceil(diseno.orden_butter(1000, 2000, 16000,
                                                       1, 40) / 2))
r["e11_coef"] = num(64 * 2 ** -16 * 16384, 0)
r["e11_total"] = num(64 * 2 ** -16 * 16384 + 0.5, 1)
r12 = math.sqrt(0.9)
th = math.acos(1.8 / (2 * r12))
r["e12_r"] = num(r12, 4)
r["e12_th"] = num(th, 4)
r["e12_f"] = f"{num(th / (2 * math.pi) * 16000, 0)} Hz"
c = diseno.biquad_rbj("notch", 50, 1000, 10)
r["e13_w0"] = num(2 * math.pi * 50 / 1000, 5)
r["e13_alfa"] = num(math.sin(2 * math.pi * 50 / 1000) / 20, 5)
r["e13_a0"] = num(1 + math.sin(2 * math.pi * 50 / 1000) / 20, 5)
for k, v in zip(("b0", "b1", "b2", "a1", "a2"), c[[0, 1, 2, 4, 5]]):
    r[f"e13_{k}"] = num(v, 5)
r["e13_dc"] = num((c[0] + c[1] + c[2]) / (1 + c[4] + c[5]), 6)
r["e13_r"] = num(math.sqrt(c[5]), 5)
r["e13_dist"] = num(1 - math.sqrt(c[5]), 5)
r["e14_m"] = "127"
r["e14_ms"] = f"{num(127 / 2000 * 1000, 1)} ms"
r["e14_diez"] = f"{num(10 / 2000 * 1000, 0)} ms"
r["e14_total"] = f"{num(127 / 2000 * 1000 + 5, 1)} ms"
_, h = signal.sosfreqz(diseno.iir_sos("butter", 4, 3, 80),
                       worN=[20.0, 30.0], fs=80)
r["e15_at20"] = f"{num(20 * math.log10(abs(h[0])), 0)} dB"
r["e15_at30"] = f"{num(20 * math.log10(abs(h[1])), 0)} dB"
s17 = diseno.iir_sos("cheby1", 4, 3500, 16000, rizado_db=0.5)
_, h = signal.sosfreqz(s17, worN=np.linspace(1, 3400, 500), fs=16000)
db17 = 20 * np.log10(np.abs(h))
r["e17_rizado"] = f"{num(db17.max() - db17.min(), 2)} dB"

print(json.dumps(r, ensure_ascii=False))
