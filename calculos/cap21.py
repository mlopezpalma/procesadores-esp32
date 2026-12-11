"""Capítulo 21 — Acelerómetros, giróscopos e IMU.

Imprime un único JSON {clave: texto ya formateado} que el capítulo
cita con {=cap21.clave}.

Hipótesis y fuentes:
- Acelerómetro MEMS de ejemplo (valores SUPUESTOS, del orden de los
  de un sensor de consumo; ningún fabricante publica los suyos):
  placa de silicio de 400 × 400 × 20 µm (densidad 2330 kg/m³), cuatro
  muelles de flexión de 300 × 3 × 20 µm (módulo de Young del silicio
  ≈ 169 GPa), peine de 40 pares de dedos de 150 µm de solape,
  20 µm de alto y 1,5 µm de separación, factor de calidad Q = 1 y
  T = 300 K.
- Giróscopo MEMS de ejemplo (SUPUESTO): masa excitada a 25 kHz con
  5 µm de amplitud; modo de detección a 26 kHz.
- Ruido: densidades espectrales de las hojas de datos (MPU-6050:
  400 µg/√Hz y 0,005 °/s/√Hz; ICM-42688-P: 70 µg/√Hz y
  0,0028 °/s/√Hz). Ruido rms = densidad·√(ancho de banda), sin el
  factor π/2 de un filtro de un polo.
- Tolerancias de cero del MPU-6050: ±20 °/s (giro); ±50 mg en x e y
  (acelerómetro), de su hoja de datos.
- Escalas de los registros del ADXL345 (hoja de datos): 62,5 mg/LSB
  (THRESH_FF, THRESH_TAP), 5 ms/LSB (TIME_FF), 625 µs/LSB (DUR).
- Filtros y calibración: se ejecutan los programas de python/imu con
  los datos sintéticos (verdad conocida).
"""
import json
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "python"))

import numpy as np  # noqa: E402

from imu import calibracion, espectro, filtros, sintetico  # noqa: E402

KB = 1.380649e-23      # J/K
EPS0 = 8.8541878128e-12  # F/m
G0 = 9.80665           # m/s²


def coma(x, dec=1):
    return f"{x:.{dec}f}".replace(".", ",")


def sig(x, cifras=2):
    """Redondeo a cifras significativas, con coma."""
    if x == 0:
        return "0"
    dec = max(0, cifras - 1 - int(math.floor(math.log10(abs(x)))))
    return coma(round(x, dec), dec)


out = {}

# --- Acelerómetro MEMS: masa, muelle, frecuencia y sensibilidad ---
L, A, H = 400e-6, 400e-6, 20e-6
m = 2330 * L * A * H
E, Lv, wv = 169e9, 300e-6, 3e-6
k1 = E * H * wv ** 3 / Lv ** 3        # viga guiada-guiada, en el plano
k = 4 * k1
w0 = math.sqrt(k / m)
f0 = w0 / (2 * math.pi)
x_g = G0 / w0 ** 2                    # desplazamiento por 1 g
out["m_ug"] = f"≈ {sig(m * 1e9, 2)} µg"
out["k1"] = f"≈ {sig(k1, 2)} N/m"
out["k"] = f"≈ {sig(k, 2)} N/m"
out["f0"] = f"≈ {sig(f0 / 1e3, 2)} kHz"
out["x_g_nm"] = f"≈ {sig(x_g * 1e9, 2)} nm"
Nd, Ls, d = 40, 150e-6, 1.5e-6
C0 = Nd * EPS0 * Ls * H / d
dC = 2 * C0 * x_g / d                 # diferencial, pequeña señal
out["c0_pf"] = f"≈ {sig(C0 * 1e12, 2)} pF"
out["dc_ff"] = f"≈ {sig(dC * 1e15, 2)} fF"
out["dc_39mg_af"] = f"≈ {sig(dC * 3.9e-3 * 1e18, 2)} aF"
out["x_39mg_pm"] = f"≈ {sig(x_g * 3.9e-3 * 1e12, 2)} pm"
Q, T = 1.0, 300.0
an = math.sqrt(4 * KB * T * w0 / (m * Q))
out["brown_ug"] = f"≈ {sig(an / G0 * 1e6, 2)} µg/√Hz"
out["amort"] = f"≈ {sig(m * w0 / Q * 1e6, 2)} µN·s/m"
# respuesta en frecuencia: |H| = 1/√((1 − r²)² + (r/Q)²)
for f in (100, 1000, 3000):
    r = f / f0
    h = 1 / math.sqrt((1 - r * r) ** 2 + (r / Q) ** 2)
    out[f"h_{f}"] = f"{coma(h, 3)}"

# --- Giróscopo MEMS: Coriolis ---
fd, xd, fsen = 25e3, 5e-6, 26e3
vd = 2 * math.pi * fd * xd
out["v_exc"] = f"≈ {coma(vd, 2)} m/s"
for gdps in (1, 250):
    om = math.radians(gdps)
    ac = 2 * om * vd
    xs = ac / (2 * math.pi * fsen) ** 2
    out[f"cor_a_{gdps}"] = f"≈ {sig(ac / G0 * 1e3, 2)} mg"
    out[f"cor_x_{gdps}"] = (f"≈ {sig(xs * 1e12, 2)} pm" if xs < 1e-9
                            else f"≈ {sig(xs * 1e9, 2)} nm")
tierra = 2 * math.pi / 86164.1        # día sidéreo
out["tierra_dps"] = f"≈ {coma(math.degrees(tierra), 4)} °/s"
out["tierra_dph"] = f"≈ {coma(math.degrees(tierra) * 3600, 1)} °/h"

# --- Ruido frente a ancho de banda ---
for nombre, da, dg in (("mpu", 400e-6, 0.005), ("icm", 71e-6, 0.0028)):
    for bw in (21, 44, 94, 260):
        sa = da * math.sqrt(bw)
        out[f"ra_{nombre}_{bw}"] = f"≈ {sig(sa * 1e3, 2)} mg"
        out[f"rg_{nombre}_{bw}"] = f"≈ {sig(dg * math.sqrt(bw), 2)} °/s"
        out[f"rt_{nombre}_{bw}"] = f"≈ {sig(math.degrees(sa), 2)}°"
out["brown_frente_mpu"] = f"≈ {round(400e-6 / (an / G0))}"

# --- Deriva del giróscopo ---
out["deriva_zro_10s"] = f"{20 * 10} °"
out["deriva_005_min"] = f"{coma(0.05 * 60, 0)}°"
out["arw_60s"] = f"≈ {coma(0.005 * math.sqrt(60), 3)}°"
out["arw_3600s"] = f"≈ {coma(0.005 * math.sqrt(3600), 2)}°"
# error de inclinación por un offset de 50 mg
out["incl_50mg"] = f"≈ {coma(math.degrees(math.asin(0.05)), 1)}°"
out["incl_res_0"] = f"≈ {coma(math.degrees(3.9e-3), 2)}°"
# θ = asen(a/g): un escalón de 3,9 mg mueve θ en 3,9 mg/cos θ
out["incl_res_85"] = (
    f"≈ {coma(math.degrees(3.9e-3 / math.cos(math.radians(85))), 1)}°")

# --- Calibración en seis posiciones (sensor simulado) ---
Mv = np.array([[1.02, 0.01, -0.005], [0.0, 0.97, 0.012],
               [0.008, -0.01, 1.04]])
bv = np.array([0.035, -0.06, 0.09])
ver, med = calibracion.simular(Mv, bv)
M2, b2 = calibracion.ajustar(ver, med)
out["cal_b_err_mg"] = f"≈ {sig(np.abs(b2 - bv).max() * 1e3, 1)} mg"
out["cal_m_err"] = f"≈ {sig(np.abs(M2 - Mv).max() * 1e3, 1)}·10⁻³"
antes = np.sqrt(np.mean((med - ver) ** 2))
despues = np.sqrt(np.mean((calibracion.corregir(med, M2, b2) - ver) ** 2))
out["cal_antes_mg"] = f"≈ {round(antes * 1e3)} mg"
out["cal_despues_mg"] = f"≈ {coma(despues * 1e3, 1)} mg"

# --- Caída libre y golpes (ADXL345) ---
for t_ms in (100, 350):
    h = 0.5 * G0 * (t_ms / 1e3) ** 2
    out[f"ff_h_{t_ms}"] = f"≈ {coma(h * 100, 0 if h > 0.1 else 1)} cm"
out["ff_t_1m"] = f"≈ {coma(math.sqrt(2 * 1 / G0) * 1e3, 0)} ms"
out["ff_v_1m"] = f"≈ {coma(math.sqrt(2 * G0 * 1), 1)} m/s"
out["ff_umbral"] = f"≈ {coma(7 * 62.5 / 1e3, 2)} g"
out["tap_umbral"] = f"{coma(48 * 62.5 / 1e3, 0)} g"
out["tap_dur"] = f"{coma(16 * 0.625, 0)} ms"

# --- Podómetro: constantes de tiempo de los filtros a 50 Hz ---
for nombre, a in (("lenta", 0.02), ("rapida", 0.3)):
    tau = -0.02 / math.log(1 - a)
    out[f"tau_{nombre}"] = (f"≈ {coma(tau, 2)} s" if tau > 0.5
                            else f"≈ {round(tau * 1e3)} ms")

# --- FFT y aliasing ---
out["fft_res"] = f"≈ {coma(1000 / 1024, 2)} Hz"
out["fft_vent"] = f"{coma(1024 / 1000, 3)} s"
out["motor_hz"] = f"≈ {coma(2900 / 60, 1)} Hz"
out["alias_312_200"] = f"{round(espectro.alias(312, 200))} Hz"
out["alias_312_1000"] = f"{round(espectro.alias(312, 1000))} Hz"
out["alias_610_1000"] = f"{round(espectro.alias(610, 1000))} Hz"
out["alias_1010_1000"] = f"{round(espectro.alias(1010, 1000))} Hz"

# --- Filtros de fusión con datos sintéticos ---
dt = 0.005
alfa = 0.5 / (0.5 + dt)
out["alfa"] = coma(alfa, 4)
out["f_cruce"] = f"≈ {coma(1 / (2 * math.pi * 0.5), 2)} Hz"
out["madg_conv"] = f"≈ {coma(math.radians(25) / 0.1, 1)} s"
d = sintetico.generar()
t = d["t"]
calma = (t >= 3) & ((t < 8) | (t >= 10.5))
sac = (t >= 8) & (t < 10)


def err(est, mascara):
    ea = est[mascara, 0] - d["alabeo"][mascara]
    ec = est[mascara, 1] - d["cabeceo"][mascara]
    return (math.sqrt(np.mean(ea ** 2)), math.sqrt(np.mean(ec ** 2)))


ests = {
    "acel": filtros.solo_acelerometro(d),
    "giro": filtros.solo_giroscopo(d, (d["alabeo"][0], d["cabeceo"][0])),
    "comp": filtros.ejecutar(filtros.Complementario(dt, 0.5, (0, 0)), d),
    "kal": filtros.ejecutar(filtros.Kalman(dt, (0, 0)), d),
    "mad": filtros.ejecutar(filtros.Madgwick(dt, 0.1, (0, 0)), d),
}
for nombre, est in ests.items():
    for zona, msk in (("calma", calma), ("sac", sac)):
        ea, ec = err(est, msk)
        out[f"e_{nombre}_{zona}_a"] = f"{coma(ea, 2)}°"
        out[f"e_{nombre}_{zona}_c"] = f"{coma(ec, 2)}°"
    e = np.abs(est[:, 0] - d["alabeo"])
    bajo = np.where(e < 2.0)[0]
    out[f"conv_{nombre}"] = (f"{coma(t[bajo[0]], 2)} s" if len(bajo)
                             else "no converge")
out["giro_final"] = f"≈ {round(abs(ests['giro'][-1, 0] - d['alabeo'][-1]))}°"
out["sigma_acel_200"] = f"≈ {coma(400e-6 * math.sqrt(100) * 1e3, 0)} mg"
out["sigma_giro_200"] = f"≈ {coma(0.005 * math.sqrt(100), 2)} °/s"

# --- Dos núcleos a 1 kHz ---
bits = 9 * (3 + 14) + 3
t_lect = bits / 400e3
out["lect14_us"] = f"≈ {round(t_lect * 1e6)} µs"
out["ocupa_1k"] = f"≈ {round(t_lect / 1e-3 * 100)} %"
out["muestra_b"] = "32 bytes"
out["cola_ms"] = "64 ms"
out["cola_b"] = f"{64 * 32} bytes"

# --- Ejercicios ---
w = math.sqrt(5 / 2e-9)
out["e1_f0"] = f"≈ {coma(w / (2 * math.pi) / 1e3, 2)} kHz"
out["e1_x"] = f"≈ {coma(9.81 / w ** 2 * 1e9, 2)} nm"
w2 = math.sqrt(5 / 4e-9)
out["e1_f0_2"] = f"≈ {coma(w2 / (2 * math.pi) / 1e3, 2)} kHz"
out["e1_x_2"] = f"≈ {coma(9.81 / w2 ** 2 * 1e9, 2)} nm"
out["e2_dc"] = f"≈ {coma(2 * 0.71e-12 * 2.7e-9 / 1.5e-6 * 1e15, 2)} fF"
for bw in (25, 400):
    sa = 220e-6 * math.sqrt(bw)
    out[f"e3_{bw}_mg"] = f"≈ {coma(sa * 1e3, 1)} mg"
    out[f"e3_{bw}_g"] = f"≈ {coma(math.degrees(sa), 2)}°"
for t in (10, 600):
    out[f"e4_ses_{t}"] = f"{coma(0.2 * t, 0)}°"
    out[f"e4_rui_{t}"] = f"≈ {coma(0.005 * math.sqrt(t), 3)}°"
ax_, ay_, az_ = -0.26, 0.45, 0.85
out["e5_alabeo"] = f"≈ {coma(math.degrees(math.atan2(ay_, az_)), 1)}°"
out["e5_cabeceo"] = (
    f"≈ {coma(math.degrees(math.atan2(-ax_, math.hypot(ay_, az_))), 1)}°")
out["e5_mod"] = f"≈ {coma(math.sqrt(ax_**2 + ay_**2 + az_**2), 3)} g"
off, esc = (1.023 - 0.987) / 2, (1.023 + 0.987) / 2
out["e6_off"] = f"{coma(off * 1e3, 0)} mg"
out["e6_esc"] = coma(esc, 3)
out["e6_corr"] = f"≈ {coma((0.512 - off) / esc, 4)} g"
out["e7_t"] = f"{30 * 5} ms"
out["e7_u"] = f"{coma(6 * 62.5, 0)} mg"
out["e7_h"] = f"≈ {coma(0.5 * 9.81 * 0.15 ** 2 * 100, 1)} cm"
for f in (120, 360, 610):
    out[f"e8_{f}"] = f"{round(espectro.alias(f, 500))} Hz"
out["e9_alfa"] = coma(0.8 / 0.81, 4)
out["e9_fc"] = f"≈ {coma(1 / (2 * math.pi * 0.8), 2)} Hz"
out["e9_err"] = f"≈ {coma(0.4 * 0.8, 2)}°"
out["e10_ram"] = f"{200 * 32} bytes"
fg = 1480 / 60
out["e11_fg"] = f"≈ {coma(fg, 2)} Hz"
out["e11_f7"] = f"≈ {coma(7 * fg, 1)} Hz"
out["e11_fsmin"] = f"≈ {round(14 * fg)} Hz"
out["e11_df"] = f"≈ {coma(1000 / 2048, 2)} Hz"
out["e11_vent"] = f"≈ {coma(2.048, 2)} s"
for n in (6, 14):
    tb = (9 * (3 + n) + 3) / 400e3
    out[f"e11_{n}_us"] = f"≈ {round(tb * 1e6)} µs"
    out[f"e11_{n}_pc"] = f"≈ {round(tb / 1e-3 * 100)} %"

print(json.dumps(out, ensure_ascii=False, indent=1))
