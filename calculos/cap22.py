"""Capítulo 22 — Distancia, presencia y radar.

Imprime un único JSON {clave: texto ya formateado} que el capítulo
cita con {=cap22.clave}.

Hipótesis y fuentes:
- Sonido en aire seco como gas ideal: c = √(γ·R·T/M), γ = 1,4,
  R = 8,314462 J/(mol·K), M = 0,0289645 kg/mol.
- HC-SR04 (hoja de Elecfreaks): 40 kHz, 2–400 cm, ciclo de más de
  60 ms, «µs / 58 = centímetros».
- Ley de Wien: λmáx = b/T, b = 2,897771955·10⁻³ m·K; piel a 34 °C y
  pared a 20 °C, emisividad 0,98 (supuesta); σ = 5,670374·10⁻⁸.
- RCWL-0516: portadora medida de 3,181 GHz (J. Desbonnet, GitHub).
- LD2410 y LD2450 (manuales de Hi-Link): banda de 24 a 24,25 GHz,
  barrido de 250 MHz, puertas de 0,75 m (LD2410).
- FMCW: duración de rampa 100 µs, 64 rampas y muestreo de 2 MHz
  SUPUESTOS (Hi-Link no los publica); los mismos de python/radar.
- WiFi: canal 6 (2,437 GHz); OFDM de 20 MHz con 64 subportadoras
  separadas 312,5 kHz (IEEE 802.11).
"""
import json
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "python"))

from radar import fmcw  # noqa: E402

C = 299_792_458.0


def coma(x, dec=1):
    return f"{x:.{dec}f}".replace(".", ",")


def sig(x, cifras=2):
    if x == 0:
        return "0"
    dec = max(0, cifras - 1 - int(math.floor(math.log10(abs(x)))))
    return coma(round(x, dec), dec)


def sonido(celsius):
    return math.sqrt(1.4 * 8.314462 * (celsius + 273.15) / 0.0289645)


out = {}

# --- Ultrasonidos ---
for T in (0, 20, 35):
    out[f"c_{T}"] = f"≈ {coma(sonido(T), 1)} m/s"
out["c_m10"] = f"≈ {coma(sonido(-10), 1)} m/s"
out["dc_dt"] = f"≈ {coma((sonido(21) - sonido(19)) / 2, 2)} m/s por °C"
t2 = 2 * 2.0 / sonido(20)
out["tof_2m"] = f"≈ {coma(t2 * 1e3, 2)} ms"
for T in (0, 35):
    err = (sonido(T) - sonido(20)) * t2 / 2
    out[f"err_2m_{T}"] = f"≈ {coma(abs(err) * 100, 1)} cm"
out["rel_0_35"] = f"≈ {coma((sonido(35) / sonido(0) - 1) * 100, 1)} %"
out["lam_40k"] = f"≈ {coma(sonido(20) / 40e3 * 1e3, 1)} mm"
out["tof_4m"] = f"≈ {coma(2 * 4 / sonido(20) * 1e3, 1)} ms"
out["us_por_cm_20"] = f"≈ {coma(2 / sonido(20) * 1e4, 1)} µs"
out["c_58"] = f"≈ {coma(2 / 58e-6 / 100, 0)} m/s"
out["t_58"] = f"≈ {coma((2 / 58e-6 / 100 / 331.3) ** 2 * 273.15 - 273.15, 0)} °C"
out["res_1us"] = f"≈ {coma(sonido(20) * 1e-6 / 2 * 1e3, 2)} mm"
out["divisor"] = f"≈ {coma(5 * 2.0 / 3.0, 2)} V"

# --- Luz: ToF y PIR ---
out["tof_luz_1m"] = f"≈ {coma(2 / C * 1e9, 2)} ns"
out["tof_luz_1mm"] = f"≈ {coma(2e-3 / C * 1e12, 1)} ps"
out["fov_25_2m"] = f"≈ {coma(2 * 2 * math.tan(math.radians(12.5)), 2)} m"
b = 2.897771955e-3
for nombre, T in (("piel", 307.15), ("pared", 293.15)):
    out[f"wien_{nombre}"] = f"≈ {coma(b / T * 1e6, 2)} µm"
sigma, eps = 5.670374e-8, 0.98
out["exit_piel"] = f"≈ {round(eps * sigma * 307.15 ** 4)} W/m²"
out["exit_dif"] = (f"≈ {round(eps * sigma * (307.15 ** 4 - 293.15 ** 4))}"
                   " W/m²")

# --- Doppler ---
f_rcwl, f_24 = 3.181e9, 24.125e9
for v in (0.2, 1.0, 1.5):
    k = coma(v, 1).replace(",", "")
    out[f"fd_rcwl_{k}"] = f"≈ {coma(2 * v * f_rcwl / C, 1)} Hz"
    out[f"fd_24_{k}"] = f"≈ {round(2 * v * f_24 / C)} Hz"
out["lam_rcwl"] = f"≈ {coma(C / f_rcwl * 100, 1)} cm"
out["lam_24"] = f"≈ {coma(C / f_24 * 1e3, 1)} mm"
out["fd_coche"] = f"≈ {coma(2 * (50 / 3.6) * f_24 / C / 1e3, 2)} kHz"

# --- FMCW con los parámetros de python/radar ---
p = fmcw.Parametros()
out["B"] = "250 MHz"
out["res_250"] = f"≈ {coma(p.resolucion, 2)} m"
out["B_075"] = f"≈ {round(C / (2 * 0.75) / 1e6)} MHz"
out["S"] = f"{coma(p.S / 1e12, 1)} MHz/µs"
for R in (0.75, 1, 6):
    k = coma(R, 2).replace(",", "").rstrip("0")
    out[f"fb_{k}"] = f"≈ {coma(2 * p.S * R / C / 1e3, 1)} kHz"
out["tau_6"] = f"≈ {round(2 * 6 / C * 1e9)} ns"
out["n_muestras"] = f"{p.n}"
out["df_fft"] = f"{coma(1 / p.Tc / 1e3, 0)} kHz"
out["vmax"] = f"≈ {round(p.lam / (4 * p.Tr))} m/s"
out["vres"] = f"≈ {coma(p.lam / (2 * 64 * p.Tr), 2)} m/s"
out["dfase_1ms"] = f"≈ {round(math.degrees(4 * math.pi * 1 * p.Tr / p.lam))}°"
out["t_trama"] = f"{coma(64 * p.Tr * 1e3, 1)} ms"
out["radar_doble"] = f"≈ {coma(10 * math.log10(2 ** 4), 0)} dB"
v_med = fmcw.velocidad([(2.0, 0.7, 1)], p)
out["v_sim"] = f"{coma(v_med, 3)} m/s"
d, a = fmcw.perfil(fmcw.senal_if([(1.5, 0, 1), (4.2, 0, 1)], p), p)
pk = fmcw.picos(d, a)
out["pico1"] = f"{coma(pk[0], 2)} m"
out["pico2"] = f"{coma(pk[1], 2)} m"
out["amp_rel"] = f"≈ {coma((1.5 / 4.2) ** 2, 2)}"
# ángulo con dos antenas receptoras separadas λ/2
for th in (10, 30, 60):
    out[f"dphi_{th}"] = f"≈ {round(180 * math.sin(math.radians(th)))}°"

# --- LD2410 y LD2450 ---
out["inicio_puerta8_m"] = f"{coma(8 * 0.75, 0)} m"  # la 8 empieza aquí
out["bytes_basica"] = "23 bytes"
out["bytes_ing"] = "45 bytes"
bit = 10 / 256000
out["t_byte_256k"] = f"≈ {coma(bit * 1e6, 1)} µs"
out["t_basica"] = f"≈ {coma(23 * bit * 1e6, 0)} µs"
out["t_ing"] = f"≈ {coma(45 * bit * 1e3, 2)} ms"
out["t_2450"] = f"≈ {coma(30 * bit * 1e3, 2)} ms"
out["caudal_2450"] = f"{30 * 10} B/s"
out["e2450_d"] = f"≈ {round(math.hypot(782, 1713))} mm"
out["e2450_ang"] = (
    f"≈ {coma(math.degrees(math.atan2(-782, 1713)), 1)}°".replace("-", "−"))

# --- WiFi CSI ---
f_wifi = 2.437e9
out["lam_wifi"] = f"≈ {coma(C / f_wifi * 100, 1)} cm"
out["delta_wifi"] = f"≈ {coma(C / f_wifi / 2 * 100, 1)} cm"
out["sub_esp"] = "312,5 kHz"
out["banda_csi"] = f"{coma(64 * 312.5e3 / 1e6, 0)} MHz"
out["csi_bytes_s"] = f"{50 * 128} B/s"

# --- Ejercicios ---
c30 = sonido(30)
out["e1_c"] = f"≈ {coma(c30, 1)} m/s"
out["e1_t"] = f"≈ {coma(2 * 1.5 / c30 * 1e3, 2)} ms"
out["e1_d343"] = f"≈ {coma(343 * (2 * 1.5 / c30) / 2 * 100, 1)} cm"
out["e1_err"] = f"≈ {coma((1.5 - 343 * (2 * 1.5 / c30) / 2) * 100, 1)} cm"
out["e4_t"] = f"≈ {coma(2 * 1.2 / C * 1e9, 1)} ns"
out["e4_spot"] = f"≈ {coma(2 * 1.5 * math.tan(math.radians(12.5)), 2)} m"
out["e5_cuerpo"] = f"≈ {coma(b / 310.15 * 1e6, 2)} µm"
out["e5_rad"] = f"≈ {coma(b / 333.15 * 1e6, 2)} µm"
for nom, v in (("andar", 1.2), ("aspa", 5.0)):
    out[f"e6_{nom}_rcwl"] = f"≈ {coma(2 * v * f_rcwl / C, 1)} Hz"
    out[f"e6_{nom}_24"] = f"≈ {round(2 * v * f_24 / C)} Hz"
S7 = 250e6 / 50e-6
out["e7_S"] = f"{coma(S7 / 1e12, 0)} MHz/µs"
out["e7_fb3"] = f"≈ {coma(2 * S7 * 3 / C / 1e3, 0)} kHz"
out["e7_res"] = f"≈ {coma(C / (2 * 250e6), 2)} m"
out["e7_B02"] = f"≈ {round(C / (2 * 0.2) / 1e6)} MHz"
lam = C / 24.125e9
out["e8_vmax"] = f"≈ {coma(lam / (4 * 100e-6), 0)} m/s"
out["e8_vres"] = f"≈ {coma(lam / (2 * 32 * 100e-6), 2)} m/s"
out["e10_d"] = f"≈ {round(math.hypot(612, 1000))} mm"
out["e10_ang"] = f"≈ {coma(math.degrees(math.atan2(612, 1000)), 1)}°"
out["e11_bytes_s"] = f"{45 * 10} B/s"
out["e11_ocupa"] = f"≈ {coma(45 * 10 * 10 / 256000 * 100, 2)} %"
out["e12_ld_w"] = f"{coma(5 * 0.080, 1)} W"
out["e12_ld_kwh"] = f"≈ {coma(5 * 0.080 * 8760 / 1000, 1)} kWh"
out["e12_pir_mw"] = f"{coma(5 * 50e-6 * 1e3, 2)} mW"
out["e12_bat_ld"] = f"≈ {coma(2000 / 80, 0)} h"
out["e12_bat_pir"] = f"≈ {coma(2000 / 0.05 / 24, 0)} días"

out["e13_fase"] = f"≈ {round(0.06 / (C / f_wifi) * 360)}°"
out["e3_11"] = f"{coma(5 / 2, 2)} V"

print(json.dumps(out, ensure_ascii=False, indent=1))
