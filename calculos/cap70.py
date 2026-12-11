"""Capítulo de voz (número provisional 80): reducción de ruido,
filtros adaptativos, retardo y suma, detector de voz, MFCC, ESP-SR y
Whisper.

Imprime un único JSON {clave: texto ya formateado} para el maquetador.
Los resultados «simulados» salen de python/voz con las señales de
prueba de semilla fija (voz sintética de 5 s), no de grabaciones.
Fuentes de los datos que no son cálculos:
  - ESP-SR, página de rendimiento (docs.espressif.com/projects/esp-sr,
    ESP32-S3, consultada el 2026-12-03): WakeNet9 3,0 ms y MultiNet7
    11 ms por trama de 32 ms; AFE «MR» de bajo coste 8,8 % + 9,8 % de
    CPU; «MMNR» 23,7 % + 22,9 %.
  - faster-whisper, README (versión 1.2.1): 13 min de audio con el
    modelo small en un i7-12700K, 8 hilos: 1 min 42 s en int8.
  - INMP441 (DS-INMP441 rev. 1.1): −26 dBFS con 94 dB SPL.
  - c = 343 m/s (aire a 20 °C).
"""
import json
import math
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "python"))
from voz import adaptativos as A  # noqa: E402
from voz import haz, mfcc as M, reduccion as R, senales as S  # noqa: E402
from voz import vad as V  # noqa: E402


def num(x, dec=1):
    s = f"{x:,.{dec}f}".replace(",", " ").replace(".", ",")
    return s.replace("-", "−")


r = {}
FS = 16000
C = 343.0
# ------------------------------------------------ SNR y tramas
r["snr_ej_ps"] = "0,01"
r["snr_ej_pr"] = "0,001"
r["snr_ej"] = f"{num(10 * math.log10(0.01 / 0.001), 0)} dB"
r["db3_factor"] = num(10 ** 0.3, 2)
r["trama_ms"] = f"{num(R.N / FS * 1000, 0)} ms"
r["salto_ms"] = f"{num(R.H / FS * 1000, 0)} ms"
r["retardo_ms"] = f"{num(R.RETARDO / FS * 1000, 0)} ms"
r["cajon_hz"] = f"{num(FS / R.N, 2)} Hz"
r["cajones"] = num(R.N // 2 + 1, 0)
r["ruido_ini_ms"] = f"{num(10 * R.H / FS * 1000, 0)} ms"
prm = R.Parametros()
r["lam_tramas"] = num(1 / (1 - prm.lam), 0)
r["lam_ms"] = f"≈ {num(1 / (1 - prm.lam) * R.H / FS * 1000, 0)} ms"
r["dd_tramas"] = num(1 / (1 - prm.a_dd), 0)
r["gmin_db"] = f"{num(20 * math.log10(prm.g_min), 0)} dB"
r["kappa_db"] = f"{num(10 * math.log10(prm.kappa), 0)} dB"
r["beta_db"] = f"{num(10 * math.log10(prm.beta), 0)} dB"
# ganancias de ejemplo
for g_db in (0, 3, 10):
    g = 10 ** (g_db / 10)
    pot = math.sqrt(max(1 - 1 / g, 0))
    ber = math.sqrt(min(max(1 - 2 / g, 0.02 / g), 1))
    xi = max(g - 1, 0)
    wie = max(xi / (1 + xi), 0.1)
    r[f"g_pot_{g_db}"] = (f"{num(20 * math.log10(pot), 1)} dB" if pot > 0
                          else "−∞ dB")
    r[f"g_ber_{g_db}"] = f"{num(20 * math.log10(ber), 1)} dB"
    r[f"g_wie_{g_db}"] = f"{num(20 * math.log10(wie), 1)} dB"
r["g_wie_xi1"] = f"{num(20 * math.log10(0.5), 1)} dB"
# coste: dos FFT de 512 por bloque de 16 ms
mariposas = (R.N // 2) * int(math.log2(R.N))
r["fft_mariposas"] = num(mariposas, 0)
r["red_flops"] = num(2 * mariposas * 10 + 8 * R.N, 0)
r["presu_ciclos"] = num(240e6 * R.H / FS, 0)

# ------------------------------------------------ simulaciones
s, mascara = S.voz_sintetica(5.0)
ruidos = {"blanco": S.ruido_blanco(len(s)), "rosa": S.ruido_rosa(len(s)),
          "50": S.zumbido(len(s))}
for nombre, ruido in ruidos.items():
    x, _ = S.mezclar(s, ruido, 5)
    base = S.snr_db(s, x)
    for modo in ("puerta", "sustraccion", "wiener"):
        y, g, _, _ = R.procesar(x, R.Parametros(modo=modo), True)
        r[f"mej_{modo}_{nombre}"] = (
            f"{num(S.snr_db(s, y, R.RETARDO) - base, 1)} dB")
        if nombre == "blanco":
            r[f"musical_{modo}"] = num(R.picos_aislados(g), 0)
r["tramas_5s"] = num(len(s) // R.H, 0)

# ------------------------------------------------ LMS y NLMS
L, mu = 32, 0.005
r["lms_L"] = num(L, 0)
r["lms_mu"] = num(mu, 3)
r["lms_mumax"] = num(A.mu_max_lms(L, 1.0), 4)
r["lms_pend"] = f"{num(A.pendiente_db(mu, 1.0, L), 3)} dB"
r["lms_pend_aprox"] = f"{num(-20 / math.log(10) * mu, 3)} dB"
r["lms_tau"] = num(A.constante_tiempo(mu, 1.0), 0)
r["lms_40db"] = num(-40 / A.pendiente_db(mu, 1.0, L), 0)
r["lms_40db_ms"] = f"≈ {num(-40 / A.pendiente_db(mu, 1.0, L) / FS * 1000, 0)} ms"
rng = np.random.default_rng(6)
h = rng.normal(0, 1, L) * np.exp(-np.arange(L) / 6)
h /= np.linalg.norm(h)
xl = rng.normal(0, 1, 6000)
dl = np.convolve(xl, h)[:6000] + 1e-3 * rng.normal(size=6000)
_, _, hist = A.lms(xl, dl, L, mu, h_real=h)
r["lms_pend_medida"] = f"{num((hist[1200] - hist[200]) / 1000, 3)} dB"
r["lms_suelo"] = f"≈ {num(np.mean(hist[-1000:]), 0)} dB"
# ejemplo de diseño del capítulo: NLMS de 64 coeficientes
r["nlms_L"] = "64"
r["nlms_ms"] = f"{num(64 / FS * 1000, 0)} ms"
r["nlms_m"] = f"≈ {num(64 / FS * C, 2)} m"
r["mumax_ej"] = num(A.mu_max_lms(64, 0.01), 2)
# cancelación con referencia (prueba de test_voz)
rr = S.ruido_rosa(len(s), 9)
cam = np.random.default_rng(10).normal(0, 1, 16) * np.exp(-np.arange(16) / 6)
cam /= np.linalg.norm(cam)
d = s + 0.5 * np.convolve(rr, cam)[:len(s)]
e, _, _ = A.nlms(rr, d, 32, 0.05)
m2 = len(s) // 2
r["ref_antes"] = f"{num(S.snr_db(s[m2:], d[m2:]), 1)} dB"
r["ref_despues"] = f"{num(S.snr_db(s[m2:], e[m2:]), 1)} dB"
r["ref_mejora"] = f"{num(S.snr_db(s[m2:], e[m2:]) - S.snr_db(s[m2:], d[m2:]), 0)} dB"
# eco
lejos = S.ruido_rosa(len(s), 11) * 0.05
sala = A.respuesta_sala(512, FS, 0.05, retardo=40)
eco = np.convolve(lejos, sala)[:len(s)]
# con un ruido de micrófono 46 dB por debajo del eco (0,5 %)
ruido_mic = S.ruido_blanco(len(s), 0.005 * np.std(eco), 19)
e, _, _ = A.nlms(lejos, eco + ruido_mic, 512, 0.5)
r["erle_sim"] = f"{num(A.erle_db(eco + ruido_mic, e, m2), 0)} dB"
r["erle_ruido"] = "46 dB"
cerca = np.concatenate([np.zeros(m2), s[:len(s) - m2]])
dd = eco + cerca
_, w_sin, _ = A.nlms(lejos, dd, 512, 0.5)
_, w_con, _ = A.nlms(lejos, dd, 512, 0.5, geigel=0.5, retencion=480)
des = lambda w: 10 * math.log10(np.sum((w - sala) ** 2) / np.sum(sala ** 2))  # noqa
r["dt_sin"] = f"{num(des(w_sin), 1)} dB"
r["dt_con"] = f"{num(des(w_con), 1)} dB"
r["geigel_ms"] = f"{num(480 / FS * 1000, 0)} ms"
# coste del AEC
for Lc in (256, 4800):
    r[f"aec_mmac_{Lc}"] = num(2 * Lc * FS / 1e6, 1)
r["aec256_ms"] = f"{num(256 / FS * 1000, 0)} ms"
r["aec256_m"] = f"≈ {num(256 / FS * C, 1)} m"
r["t60_salon"] = "0,3 s"
r["aec_L_salon"] = num(0.3 * FS, 0)
r["aec_ciclos_s"] = num(240, 0)
# intercomunicador
r["ic_retardo_ms"] = f"{num(640 / FS * 1000, 0)} ms"
r["ic_jitter_ms"] = f"{num(8 * 256 / FS * 1000, 0)} ms"
r["ic_bytes_s"] = num((256 * 2 + 4) * FS / 256, 0)
r["ic_kbits"] = f"≈ {num((256 * 2 + 4 + 28) * 8 * FS / 256 / 1000, 0)} kbit/s"

# ------------------------------------------------ retardo y suma
for dcm in (4, 6):
    dm = dcm / 100
    r[f"tau_max_us_{dcm}"] = f"{num(dm / C * 1e6, 0)} µs"
    r[f"tau_max_m_{dcm}"] = num(dm / C * FS, 2)
    r[f"falias_{dcm}"] = f"≈ {num(haz.f_aliasing(dm), 0)} Hz"
r["tau30_us"] = f"{num(haz.retardo_s(0.04, 30) * 1e6, 0)} µs"
r["tau30_m"] = num(haz.retardo_s(0.04, 30) * FS, 2)
r["d_max_4k"] = f"≈ {num(C / (2 * 4000) * 100, 1)} cm"
r["haz_1k_90"] = f"{num(20 * math.log10(haz.patron(1000, 90, 0.04, 0)), 1)} dB"
r["haz_3k_90"] = f"{num(20 * math.log10(haz.patron(3000, 90, 0.04, 0)), 1)} dB"
r["haz_m"] = f"{num(10 * math.log10(2), 2)} dB"
r["haz_m8"] = f"{num(10 * math.log10(8), 1)} dB"
r["lambda_500"] = f"≈ {num(C / 500 * 100, 0)} cm"
r["fir_k_ms"] = f"{num(15 / FS * 1000, 2)} ms"
x1, x2 = haz.onda_plana(s, FS, 0.04, 30)
n1 = S.ruido_blanco(len(s), 0.05, 12)
n2 = S.ruido_blanco(len(s), 0.05, 13)
y = haz.retardo_y_suma(x1 + n1, x2 + n2, 0.04, 30, FS)
limpia = haz.retardo_y_suma(x1, x2, 0.04, 30, FS)
gan = (10 * math.log10(np.mean(limpia ** 2) / np.mean((y - limpia) ** 2))
       - 10 * math.log10(np.mean(x1 ** 2) / np.mean(n1 ** 2)))
r["haz_sim"] = f"{num(gan, 2)} dB"
r["barrido_mac"] = num(13 * 31 * FS / 1e6, 1)

# ------------------------------------------------ detector de voz
r["vad_bloque_ms"] = f"{num(256 / FS * 1000, 0)} ms"
r["vad_subida_s"] = f"{num(0.02 * FS / 256, 2)} dB/s"
r["vad_reten_ms"] = f"{num(6 * 256 / FS * 1000, 0)} ms"
for snr in (20, 10, 0):
    xv, _ = S.mezclar(s, S.ruido_blanco(len(s), semilla=14), snr)
    r[f"vad_acierto_{snr}"] = f"{num(100 * V.acierto(V.decidir(xv), mascara), 0)} %"
r["previo_80d"] = f"{num(32 * 256 / FS, 2)} s"
r["previo_80g"] = f"{num(20 * 256 / FS, 2)} s"
r["wav_bytes_s"] = num(2 * FS, 0)
r["wav_hora_mb"] = f"≈ {num(2 * FS * 3600 / 1e6, 0)} MB"
r["frase_kb"] = f"{num((44 + 3 * FS * 2) / 1000, 0)} kB"

# ------------------------------------------------ MFCC
b = M.bordes()
cpf = M.cajones_por_filtro()
r["mel_1000"] = num(float(M.hz_a_mel(1000)), 0)
r["mel_8000"] = num(float(M.hz_a_mel(8000)), 0)
r["mel_paso"] = num(float(M.hz_a_mel(8000)) / 27, 1)
r["mel_c1"] = f"{num(b[1], 0)} Hz"
r["mel_c26"] = f"{num(b[26], 0)} Hz"
r["mel_ancho1"] = f"{num(b[2] - b[0], 0)} Hz"
r["mel_ancho26"] = f"{num(b[27] - b[25], 0)} Hz"
r["mel_caj1"] = num(int(cpf[0]), 0)
r["mel_caj26"] = num(int(cpf[-1]), 0)
r["mfcc_por_s"] = num(13 * FS / M.SALTO, 0)
r["mfcc_tramas_1s"] = num((FS - M.VENTANA) // M.SALTO + 1, 0)
r["mfcc_1s"] = num(13 * ((FS - M.VENTANA) // M.SALTO + 1), 0)
r["mfcc_mem_kb"] = f"≈ {num((400 + 512 * 2 + 257 + 13 * 26) * 4 / 1024 + 257 * 2 / 1024, 1)} kB"
r["preenf_db"] = f"{num(20 * math.log10(abs(1 - 0.97 * np.exp(-1j * math.pi * 4000 / 8000))) - 20 * math.log10(abs(1 - 0.97 * np.exp(-1j * math.pi * 100 / 8000))), 0)} dB"
r["c0_12db"] = num(math.log(16) * math.sqrt(26), 2)

# ------------------------------------------------ ESP-SR y Whisper
r["wn9_pct"] = f"≈ {num(100 * 3.0 / 32, 0)} %"
r["mn7_pct"] = f"≈ {num(100 * 11 / 32, 0)} %"
r["afe_mr_pct"] = f"{num(8.8 + 9.8, 1)} %"
r["afe_mmnr_pct"] = f"{num(23.7 + 22.9, 1)} %"
r["trama_sr"] = num(0.032 * FS, 0)
r["fw_rtf"] = num((60 + 42) / (13 * 60), 2)
r["fw_frase_s"] = f"≈ {num(3 * (60 + 42) / (13 * 60), 1)} s"
r["spl_off"] = f"{num(94 + 26, 0)} dB"
r["ac_tmax"] = num(FS / 80, 0)
r["ac_tmin"] = num(FS / 400, 0)

r["mm_us"] = f"{num(0.001 / C * 1e6, 1)} µs"
r["mm_pct"] = f"{num(100 * 0.001 / 0.04, 1)} %"
# ReductorRuido: 5 vectores de N y 3 de N/2 + 1 en float
r["red_bytes"] = num((5 * R.N + 3 * (R.N // 2 + 1)) * 4, 0)
# ------------------------------------------------ ejercicios
r["ej1_s"] = "0,1"
r["ej1_r"] = "0,03"
r["ej1_snr"] = f"≈ {num(20 * math.log10(0.1 / 0.03), 1)} dB"
r["ej1_r6"] = num(0.03 / 10 ** (6 / 20), 3)
r["ej2_res"] = f"{num(FS / 1024, 3)} Hz"
r["ej2_ret"] = f"{num(512 / FS * 1000, 0)} ms"
r["ej2_tps"] = num(FS / 512, 2)
r["ej2_tps512"] = num(FS / 256, 1)
r["ej3_wie"] = f"≈ {num(20 * math.log10(3 / 4), 1)} dB"
r["ej3_pot"] = f"≈ {num(20 * math.log10(math.sqrt(0.75)), 2)} dB"
r["ej4_s"] = f"{num(6 / (0.02 * FS / 256), 1)} s"
r["ej4_subida"] = f"{num(6 / (FS / 256), 3)} dB"
s2 = 0.05 ** 2
r["ej5_s2"] = num(s2, 4)
r["ej5_mumax"] = num(A.mu_max_lms(128, s2), 2)
r["ej5_mu"] = num(A.mu_max_lms(128, s2) / 10, 3)
r["ej5_tau"] = num(A.constante_tiempo(A.mu_max_lms(128, s2) / 10, s2), 0)
r["ej5_tau_ms"] = f"{num(A.constante_tiempo(A.mu_max_lms(128, s2) / 10, s2) / FS * 1000, 0)} ms"
r["ej5_mumax2"] = num(A.mu_max_lms(128, 0.04), 3)
dir_m = 1.5 / C * FS
r["ej6_dir_ms"] = f"{num(1.5 / C * 1000, 2)} ms"
r["ej6_dir"] = num(dir_m, 0)
r["ej6_refl"] = num(0.015 * FS, 0)
r["ej6_L"] = num(round(dir_m) + 0.015 * FS, 0)
r["ej6_L2"] = "512"
r["ej6_mmac"] = num(2 * 512 * FS / 1e6, 1)
r["ej6_L3"] = "256"
r["ej6_mmac3"] = num(2 * 256 * FS / 1e6, 1)
t7 = haz.retardo_s(0.05, 45)
r["ej7_us"] = f"{num(t7 * 1e6, 0)} µs"
r["ej7_m"] = num(t7 * FS, 2)
r["ej7_alias"] = f"{num(haz.f_aliasing(0.05), 0)} Hz"
r["ej7_b"] = num(float(haz.patron(1000, -45, 0.05, 45)), 3)
r["ej7_db"] = f"{num(20 * math.log10(float(haz.patron(1000, -45, 0.05, 45))), 1)} dB"
r["ej8_c512"] = num(int(M.cajones_por_filtro(FS, 512)[0]), 0)
r["ej8_c256"] = num(int(M.cajones_por_filtro(FS, 256)[0]), 0)
r["ej8_tramas"] = num((FS - 400) // 320 + 1, 0)
r["ej8_num"] = num(13 * ((FS - 400) // 320 + 1), 0)
r["ej10_db"] = f"{num(20 * math.log10(24 / 20), 1)} dB"
r["ej11_48k_mb"] = f"≈ {num(2 * 48000 * 3600 / 1e6, 0)} MB"
r["ej11_parada"] = f"{num(8 * 256 / FS * 1000, 0)} ms"
r["ej11_parada48"] = f"≈ {num(8 * 256 / 48000 * 1000, 1)} ms"
r["ej13_b"] = num(float(haz.patron(500, -60, 0.04, 30)), 3)
u13 = math.sin(math.radians(-60)) - math.sin(math.radians(30))
d13 = C / (3 * 500 * abs(u13))
r["ej13_d"] = f"≈ {num(d13 * 100, 1)} cm"
r["ej13_alias"] = f"≈ {num(haz.f_aliasing(d13), 0)} Hz"
r["ej14_p"] = f"≈ {num(100 * math.exp(-4), 1)} %"

print(json.dumps(r, ensure_ascii=False))
