"""Capítulo 27 — números calculados: paso a paso, controladores, rampas y servos.

Hipótesis del motor (MOTOR_EJEMPLO de python/control/paso_a_paso.py): NEMA 17 de
1,7 A, 1,5 Ω, 2,8 mH, 0,40 N·m de par de retención, 54 g·cm² de rotor, 200 pasos.
Fórmulas de las hojas de datos:
- A4988 (Allegro): ITripMAX = VREF / (8 · RS); en paso completo cada fase va al 70,71 %.
- DRV8825 (TI SLVSA73): ICHOP = VxREF / (5 · RISENSE).
- TMC2209 (ADI/Trinamic) y TMCStepper.cpp: IRMS = (CS+1)/32 · VFS/(RSENSE + 0,02 Ω) / √2,
  VFS = 0,325 V (vsense = 0) o 0,180 V (vsense = 1).
- AccelStepper 1.64 (AccelStepper.cpp, ecuaciones de D. Austin): c0 = 0,676·√(2/a).
- FastAccelStepper 2.0.2 (FastAccelStepper.h): v_h = √(1,5·a·s_h).
- FTServo 2.0.0 (SCS.cpp): trama = FF FF ID LEN INST … CHK.
Imprime un único JSON {clave: texto ya formateado}.
"""
import json
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "python"))
from control import paso_a_paso as pp  # noqa: E402


def es(x, dec=1):
    return f"{x:,.{dec}f}".replace(",", " ").replace(".", ",").replace("-", "−")


M = pp.MOTOR_EJEMPLO
r = {}
# ---------------------------------------------------------- física del motor
r["tau"] = f"≈ {es(M.tau * 1e3, 2)} ms"
r["km"] = f"≈ {es(M.km, 3)} N·m/A"
r["t_micro"] = f"≈ {es(M.T_micro, 2)} N·m"
r["roz"] = "0,05 N·m"
r["paso"] = f"{es(360 / M.pasos_vuelta, 1)}°"
r["micro16"] = f"≈ {es(360 / M.pasos_vuelta / 16, 3)}°"
r["micro256"] = f"≈ {es(360 / M.pasos_vuelta / 256, 4)}°"
r["pasos_vuelta_16"] = es(M.pasos_vuelta * 16, 0)
r["v_rI"] = f"{es(M.R * M.I_n, 2)} V"
for V in (12, 24):
    r[f"tsub_{V}"] = f"≈ {es(pp.tiempo_subida(M, V, M.I_n) * 1e3, 3)} ms"
    fc = pp.velocidad_esquina(M, V)
    r[f"esquina_{V}"] = f"≈ {es(fc, 0)} pasos/s"
    r[f"esquina_rpm_{V}"] = f"≈ {es(fc * 60 / M.pasos_vuelta, 0)} rpm"
    for f in (1000, 2000, 4000):
        T = pp.par_velocidad(M, V, [f])[0]
        r[f"par_{f}_{V}"] = f"≈ {es(T, 2)} N·m"
        r[f"parpc_{f}_{V}"] = f"≈ {es(100 * T / M.T_h, 0)} %"
# periodo de cada paso a 1000 pasos/s frente a τ
r["t_paso_1000"] = "1 ms"
r["ratio_tau_1000"] = f"≈ {es(1e-3 / M.tau, 2)}"
# velocidad y f.c.e.m. a 2000 pasos/s
w2000 = 2 * math.pi * 2000 / M.pasos_vuelta
r["fcem_2000"] = f"≈ {es(M.km * w2000, 1)} V"
r["xl_2000"] = f"≈ {es(M.Nr * w2000 * M.L, 1)} Ω"
r["rpm_2000"] = f"{es(2000 * 60 / M.pasos_vuelta, 0)} rpm"

# ------------------------------------------------------------- micropasos
r["err_carga_10"] = f"≈ {es(math.degrees(pp.error_por_carga(0.1 * M.T_micro, M.T_micro)), 3)}°"
r["err_carga_30"] = f"≈ {es(math.degrees(pp.error_por_carga(0.3 * M.T_micro, M.T_micro)), 3)}°"
r["parinc_16"] = f"≈ {es(100 * pp.par_incremental(16, 1.0), 1)} %"
r["parinc_2"] = f"≈ {es(100 * pp.par_incremental(2, 1.0), 1)} %"
r["parinc_256"] = f"≈ {es(100 * pp.par_incremental(256, 1.0), 2)} %"
r["parinc_16_nm"] = f"≈ {es(1e3 * pp.par_incremental(16, M.T_micro), 0)} mN·m"
r["i_micro_1_16"] = f"≈ {es(math.sin(math.pi / 32) * 100, 1)} %"

# ------------------------------------------------------------ controladores
I_LIM = 1.2   # A de pico por fase, hipótesis: ≈ 70 % del nominal, módulo sin disipador
r["i_lim"] = f"{es(I_LIM, 1)} A"
r["vref_a4988_068"] = f"≈ {es(8 * 0.068 * I_LIM, 3)} V"
r["vref_a4988_050"] = f"≈ {es(8 * 0.050 * I_LIM, 2)} V"
r["vref_a4988_100"] = f"≈ {es(8 * 0.100 * I_LIM, 2)} V"
r["a4988_paso_completo"] = f"≈ {es(0.7071 * I_LIM, 2)} A"
r["vref_drv8825"] = f"≈ {es(5 * 0.100 * I_LIM, 2)} V"
r["i_drv8825_1v"] = f"{es(1.0 / (5 * 0.100), 1)} A"
r["i_a4988_1v"] = f"≈ {es(1.0 / (8 * 0.068), 2)} A"
# TMC2209: 850 mA eficaces (≈ 1,2 A de pico) con RSENSE = 0,11 Ω
I_RMS, RS = 0.85, 0.11
cs0 = 32 * math.sqrt(2) * I_RMS * (RS + 0.02) / 0.325 - 1
cs1 = int(32 * math.sqrt(2) * I_RMS * (RS + 0.02) / 0.180 - 1)
i_real = (cs1 + 1) / 32 * 0.180 / (RS + 0.02) / math.sqrt(2)
r["tmc_irms"] = f"{es(I_RMS * 1e3, 0)} mA"
r["tmc_ipico"] = f"≈ {es(I_RMS * math.sqrt(2), 2)} A"
r["tmc_cs0"] = f"≈ {es(cs0, 1)}"
r["tmc_cs1"] = str(cs1)
r["tmc_ireal"] = f"≈ {es(i_real * 1e3, 0)} mA"
r["tmc_paso_i"] = f"≈ {es(1 / 32 * 0.180 / (RS + 0.02) / math.sqrt(2) * 1e3, 0)} mA"
r["tmc_ihold"] = f"≈ {es((int(cs1 * 0.5) + 1) / 32 * 0.180 / (RS + 0.02) / math.sqrt(2) * 1e3, 0)} mA"
r["sg_umbral_60"] = "120"
# pulsos STEP: tiempos mínimos de las hojas de datos
r["fmax_a4988"] = f"{es(1 / 2e-6 / 1e3, 0)} kHz"
r["fmax_drv8825_pulso"] = f"≈ {es(1 / 3.8e-6 / 1e3, 0)} kHz"

# ----------------------------------------------------------------- rampas
D, V, A, TJ = 3200, 3200, 6400, 0.1
r["d"] = es(D, 0)
r["v"] = es(V, 0)
r["a"] = es(A, 0)
r["t_acel"] = f"{es(V / A, 1)} s"
r["d_acel"] = f"{es(V * V / (2 * A), 0)} micropasos"
r["dur_trap"] = f"{es(pp.duracion_trapezoidal(D, V, A), 2)} s"
r["dur_s"] = f"{es(D / V + V / A + TJ, 2)} s"
r["tj"] = f"{es(TJ, 1)} s"
r["jerk"] = f"{es(A / TJ, 0)} micropasos/s³"
r["v_trasp_400"] = f"≈ {es(pp.velocidad_traspaso_lineal(A, 400), 0)} micropasos/s"
c = pp.intervalos_austin(3, A)
e = pp.intervalos_exactos(3, A)
r["c0_exacto"] = f"≈ {es(e[0] * 1e3, 2)} ms"
r["c0_austin"] = f"≈ {es(c[0] * 1e3, 2)} ms"
r["c1_exacto"] = f"≈ {es(e[1] * 1e3, 2)} ms"
r["c1_austin"] = f"≈ {es(c[1] * 1e3, 2)} ms"
# par necesario para acelerar: eje con J_total = 1e-4 kg·m² y 0,05 N·m de rozamiento (hipótesis)
J_EJE = 1e-4
alfa = A / (M.pasos_vuelta * 16) * 2 * math.pi
r["alfa_rad"] = f"≈ {es(alfa, 1)} rad/s²"
r["par_acel"] = f"≈ {es(J_EJE * alfa * 1e3, 2)} mN·m"
T_2000_12 = pp.par_velocidad(M, 12, [2000])[0]
r["amax_2000_12"] = f"≈ {es((T_2000_12 - 0.05) / J_EJE, 0)} rad/s²"
r["amax_2000_12_micro"] = f"≈ {es((T_2000_12 - 0.05) / J_EJE / (2 * math.pi) * 3200, 0)} micropasos/s²"
r["fas_kpasos"] = "200 000 pasos/s"

# --------------------------------------------------------------- resonancia
r["fn_rotor"] = f"≈ {es(pp.frecuencia_natural(M), 0)} Hz"
r["fn_carga"] = f"≈ {es(pp.frecuencia_natural(M, M.J), 0)} Hz"
r["rigidez"] = f"≈ {es(M.Nr * M.km * M.I_n, 1)} N·m/rad"
r["fn_carga_rpm"] = f"≈ {es(pp.frecuencia_natural(M, M.J) * 60 / M.pasos_vuelta, 0)} rpm"

# ------------------------------------------------------------ servos de hobby
r["servo_us_grado"] = f"≈ {es((2400 - 500) / 180, 1)} µs/°"
r["servo_pasos_20ms"] = f"{es(120 * 0.020, 1)}°"
r["sg90_180"] = f"{es(0.1 * 3, 1)} s"
r["sg90_vel"] = f"{es(60 / 0.1, 0)} °/s"

# ------------------------------------------------------------ servos serie
r["sts_cuenta"] = f"≈ {es(360 / 4096, 3)}°"
r["sts_byte"] = "10 µs"
r["sts_pet"] = "8"
r["sts_resp"] = f"{6 + 15}"
r["sts_tiempo"] = f"{es((8 + 21) * 10, 0)} µs"
r["sts_6servos"] = f"≈ {es(1 / (6 * 290e-6), 0)} Hz"
r["sts_cs_ejemplo"] = f"0x{(~(1 + 4 + 0x02 + 56 + 15)) & 0xFF:02X}"

# ------------------------------------------------- soluciones de los ejercicios
r["s1_ciclo"] = f"{es(360 / 50, 1)}°"
r["s1_paso"] = f"{es(360 / 50 / 4, 1)}°"
r["s1_pulsos"] = es(90 / (1.8 / 8), 0)
tau2 = 3e-3 / 2.0
r["s2_tau"] = f"{es(tau2 * 1e3, 1)} ms"
r["s2_t12"] = f"≈ {es(-tau2 * math.log(1 - 2.0 * 1.5 / 12) * 1e3, 3)} ms"
r["s2_t24"] = f"≈ {es(-tau2 * math.log(1 - 2.0 * 1.5 / 24) * 1e3, 3)} ms"
r["s2_ri"] = f"{es(2.0 * 1.5, 1)} V"
r["s3_vref_a"] = f"{es(8 * 0.050 * 1.0, 2)} V"
r["s3_ipc"] = f"≈ {es(0.7071 * 1.0, 2)} A"
r["s3_vref_d"] = f"{es(5 * 0.100 * 1.0, 2)} V"
cs4 = 32 * math.sqrt(2) * 1.2 * 0.13 / 0.325 - 1
r["s4_cs"] = f"≈ {es(cs4, 1)}"
r["s4_cs_ent"] = str(int(cs4))
r["s4_i"] = f"≈ {es((int(cs4) + 1) / 32 * 0.325 / 0.13 / math.sqrt(2) * 1e3, 0)} mA"
v5, a5, d5 = 4000, 8000, 6400
r["s5_ta"] = f"{es(v5 / a5, 1)} s"
r["s5_da"] = f"{es(v5 * v5 / (2 * a5), 0)} micropasos"
r["s5_t"] = f"{es(pp.duracion_trapezoidal(d5, v5, a5), 2)} s"
r["s5_lim"] = f"{es(v5 * v5 / a5, 0)} micropasos"
r["s5_vtri"] = f"≈ {es(math.sqrt(a5 * 1000), 0)} micropasos/s"
r["s5_ttri"] = f"≈ {es(pp.duracion_trapezoidal(1000, v5, a5), 3)} s"
r["s6_t"] = f"{es(d5 / v5 + v5 / a5 + 0.05, 2)} s"
r["s6_j"] = f"{es(a5 / 0.05, 0)} micropasos/s³"
r["s6_cond"] = f"{es(a5 * 0.05, 0)} micropasos/s"
a7 = 1000
e0 = math.sqrt(2 / a7)
c0 = 0.676 * e0
r["s7_e0"] = f"≈ {es(e0 * 1e3, 2)} ms"
r["s7_c0"] = f"≈ {es(c0 * 1e3, 2)} ms"
r["s7_c1"] = f"≈ {es((c0 - 2 * c0 / 5) * 1e3, 2)} ms"
r["s7_e1"] = f"≈ {es((math.sqrt(4 / a7) - e0) * 1e3, 2)} ms"
K8 = 50 * 0.17 * 1.5
f8a = math.sqrt(K8 / 54e-7) / (2 * math.pi)
f8b = math.sqrt(K8 / (254e-7)) / (2 * math.pi)
r["s8_k"] = f"{es(K8, 2)} N·m/rad"
r["s8_fa"] = f"≈ {es(f8a, 0)} Hz"
r["s8_fb"] = f"≈ {es(f8b, 0)} Hz"
r["s8_rpma"] = f"≈ {es(f8a * 60 / 200, 0)} rpm"
r["s8_rpmb"] = f"≈ {es(f8b * 60 / 200, 0)} rpm"
r["s9_usg"] = f"{es((2400 - 600) / 180, 0)} µs/°"
r["s9_paso"] = f"{es(90 * 0.020, 1)}°"
r["s9_t"] = f"{es(180 / 90, 0)} s"
r["s10_cs"] = f"0x{(~(3 + 4 + 0x02 + 56 + 2)) & 0xFF:02X}"
r["s10_suma"] = f"0x{(3 + 4 + 0x02 + 56 + 2) & 0xFF:02X}"
r["s11_t"] = f"{es((8 + 8) * 10, 0)} µs"
r["s11_f"] = f"≈ {es(1 / (8 * ((8 + 8) * 10e-6 + 100e-6)), 0)}"
r["s12_pasos"] = es(400e-6 * 10000, 0)
r["s13_sg"] = es(300 / 3 / 2, 0)
v14 = 300 / 1.5
r["s14_v"] = f"{es(v14, 0)} mm/s"
r["s14_rps"] = f"{es(v14 / 8, 0)} vueltas/s"
r["s14_pps"] = f"{es(v14 / 8 * 200, 0)} pasos completos/s"
r["s14_pps16"] = f"{es(v14 / 16 * 200, 0)} pasos completos/s"
r["s14_res8"] = f"{es(8 / 3200 * 1000, 1)} µm"
r["s14_res16"] = f"{es(16 / 3200 * 1000, 1)} µm"
r["s14_fuerza"] = "la mitad"
print(json.dumps(r, ensure_ascii=False))
