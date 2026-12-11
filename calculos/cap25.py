"""Capítulo 25 — números calculados: motor de continua, puentes H, PWM, rampa e INA219.

El motor es MOTOR_EJEMPLO de repo/python/control/motor.py: una HIPÓTESIS del libro
(motorreductor de 12 V y 37 mm), no un motor medido.

Fuentes de los datos de hojas de datos:
- L298 (ST, DS0218 Rev 5): VCEsat(H) 0,95/1,35/1,7 V y VCEsat(L) 0,85/1,2/1,6 V a 1 A;
  caída total 1,80 mín./3,2 máx. V a 1 A y 4,9 V máx. a 2 A.
- DRV8833 (TI, SLVSAR1E): RDS(on) HS 200 mΩ + LS 160 mΩ (VM = 5 V, 25 °C, 500 mA);
  325 + 275 mΩ a 85 °C; VM 2,7-10,8 V; VTRIP 160/200/240 mV.
- TB6612FNG (Toshiba): 0,5 Ω superior + inferior típ. (VM ≥ 5 V); 1,2 A medio, 3,2 A pico;
  PD 0,78 W (solo el CI).
- INA219 (TI, SBOS448): LSB de derivación 10 µV, LSB de bus 4 mV, 12 bits en 532 µs típ.,
  PGA ±40/80/160/320 mV.
Imprime un único JSON {clave: texto ya formateado}.
"""
import json
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "python"))

import numpy as np  # noqa: E402

from control.motor import (MOTOR_EJEMPLO as M, Motor, constantes_tiempo, polos,  # noqa: E402
                           regimen_permanente, rizado_corriente, rpm, simular, simular_pwm)


def es(x, dec=1):
    return f"{x:.{dec}f}".replace(".", ",").replace("-", "−")


def ap(x, dec=1, u=""):
    return f"≈ {es(x, dec)}{(' ' + u) if u else ''}"


r = {}
V = M.V_nom
# --- Parámetros (hipótesis) ---------------------------------------------
r["R"] = f"{es(M.R, 1)} Ω"
r["L"] = f"{es(M.L * 1e3, 1)} mH"
r["k"] = f"{es(M.k, 2)} V·s/rad"
r["J"] = f"{es(M.J * 1e6, 1)} × 10⁻⁶ kg·m²"
r["b"] = f"{es(M.b * 1e6, 1)} × 10⁻⁶ N·m·s/rad"
r["N"] = es(M.N, 0)
r["V"] = f"{es(V, 0)} V"

# --- Constantes de tiempo y polos -----------------------------------------
c = constantes_tiempo(M)
r["tau_e"] = f"{es(c['tau_e'] * 1e3, 2)} ms"
r["tau_m"] = ap(c["tau_m"] * 1e3, 2, "ms")
p = polos(M)
r["polo_rapido"] = ap(p[0], 0, "s⁻¹")
r["polo_lento"] = ap(p[1], 1, "s⁻¹")
r["tau_rapida"] = ap(c["tau_rapida"] * 1e3, 3, "ms")
r["tau_lenta"] = ap(c["tau_lenta"] * 1e3, 2, "ms")
r["cociente_tau"] = ap(c["tau_m"] / c["tau_e"], 0)
r["k2_rb"] = ap((M.k ** 2 + M.R * M.b) * 1e4, 2, "× 10⁻⁴ N·m·s/rad")

# --- Puntos característicos -----------------------------------------------
i_bloq = V / M.R
par_bloq = M.k * i_bloq
i0, w0 = regimen_permanente(M, V)
r["i_bloqueo"] = f"{es(i_bloq, 1)} A"
r["par_bloqueo"] = f"{es(par_bloq * 1e3, 0)} mN·m"
r["par_bloqueo_salida"] = f"{es(par_bloq * M.N, 1)} N·m"
r["w_vacio"] = ap(w0, 0, "rad/s")
r["rpm_vacio"] = ap(rpm(w0), -1 if False else 0, "rpm")
r["w_vacio_salida"] = ap(w0 / M.N, 1, "rad/s")
r["rpm_vacio_salida"] = ap(rpm(w0 / M.N), 0, "rpm")
r["i_vacio"] = ap(i0 * 1e3, 0, "mA")
r["w_ideal"] = f"{es(V / M.k, 0)} rad/s"
r["fcem_vacio"] = ap(M.k * w0, 2, "V")
# Potencia máxima (b despreciable): a mitad de par y de velocidad
p_max = V ** 2 / (4 * M.R)
r["p_max"] = f"{es(p_max, 0)} W"
r["eta_pmax"] = "50 %"
eta_max = (1 - math.sqrt(i0 / i_bloq)) ** 2
r["eta_max"] = ap(eta_max * 100, 0, "%")
i_eta = math.sqrt(i0 * i_bloq)
r["i_eta_max"] = ap(i_eta, 2, "A")
# Pico de corriente al arrancar con escalón (simulado)
d = simular(M, V, 1e-5, 3000)
r["i_pico"] = ap(d["i"].max(), 2, "A")
r["t_pico"] = ap(d["t"][d["i"].argmax()] * 1e3, 1, "ms")
r["i_pico_pc"] = ap(d["i"].max() / i_bloq * 100, 0, "%")

# --- Punto de trabajo: carga de 0,5 N·m en la salida -----------------------
tau_s = 0.5
iw, ww = regimen_permanente(M, V, tau_s / M.N)
r["carga_salida"] = f"{es(tau_s, 1)} N·m"
r["carga_motor"] = ap(tau_s / M.N * 1e3, 1, "mN·m")
r["i_trabajo"] = ap(iw, 2, "A")
r["w_trabajo_salida"] = ap(ww / M.N, 1, "rad/s")
r["rpm_trabajo_salida"] = ap(rpm(ww / M.N), 0, "rpm")
r["p_mec_trabajo"] = ap(tau_s * ww / M.N, 1, "W")
r["p_elec_trabajo"] = ap(V * iw, 1, "W")
r["eta_trabajo"] = ap(tau_s * ww / M.N / (V * iw) * 100, 0, "%")
r["p_joule_trabajo"] = ap(M.R * iw ** 2, 2, "W")
# Balance de potencias en ese punto
r["e_trabajo"] = ap(M.k * ww, 2, "V")
r["pot_conv_trabajo"] = ap(M.k * ww * iw, 2, "W")

# --- PWM y rizado ---------------------------------------------------------
for f in (1e3, 5e3, 20e3):
    r[f"rizado_{int(f / 1e3)}k"] = ap(rizado_corriente(M, V, 0.5, f), 2, "A")
r["T_20k"] = f"{es(50, 0)} µs"
r["T_sobre_tau_20k"] = ap(50e-6 / c["tau_e"], 3)
r["T_sobre_tau_1k"] = ap(1e-3 / c["tau_e"], 2)
r["rizado_bipolar_20k"] = ap(2 * V * 0.5 * 0.5 / (M.L * 20e3), 2, "A")
# Decaimiento lento frente a rápido, D = 0,3 y 0,5 (simulado)
for D in (0.3, 0.5):
    lento = simular_pwm(M, V, D, 20e3, 0.12, modo="freno", sub=50)
    rapido = simular_pwm(M, V, D, 20e3, 0.12, modo="rueda_libre", sub=50)
    tag = int(D * 100)
    wl = lento["w"][-1000:].mean()
    wr = rapido["w"][-1000:].mean()
    r[f"w_lento_{tag}"] = ap(wl, 0, "rad/s")
    r[f"w_rapido_{tag}"] = ap(wr, 0, "rad/s")
    r[f"w_lineal_{tag}"] = ap(regimen_permanente(M, D * V)[1], 0, "rad/s")
    r[f"cero_rapido_{tag}"] = ap(np.mean(rapido["i"][-1000:] == 0.0) * 100, 0, "%")
    r[f"ratio_rapido_{tag}"] = ap(wr / wl * 100, 0, "%")

# --- Controladores --------------------------------------------------------
def drv(i, r_on):
    return i * r_on, i ** 2 * r_on


for nombre, ron in (("drv25", 0.36), ("drv85", 0.60), ("tb", 0.5)):
    caida, perd = drv(1.0, ron)
    r[f"{nombre}_caida_1a"] = f"{es(caida, 2)} V"
    r[f"{nombre}_perd_1a"] = f"{es(perd, 2)} W"
    caida, perd = drv(iw, ron)
    r[f"{nombre}_caida_trab"] = ap(caida, 2, "V")
    r[f"{nombre}_perd_trab"] = ap(perd, 2, "W")
r["l298_caida_typ_1a"] = f"{es(1.35 + 1.2, 2)} V"
r["l298_perd_typ_1a"] = f"{es(1.35 + 1.2, 2)} W"
r["l298_perd_max_1a"] = f"{es(3.2, 1)} W"
r["l298_perd_max_2a"] = f"{es(4.9 * 2, 1)} W"
r["l298_perd_trab"] = ap(2.55 * iw, 1, "W")
v_l298 = V - 2.55
v_tb = V - iw * 0.5
r["v_motor_l298"] = ap(v_l298, 2, "V")
r["v_motor_l298_max"] = ap(V - 3.2, 1, "V")
r["v_motor_tb"] = ap(v_tb, 2, "V")
r["w_vacio_l298_salida"] = ap(regimen_permanente(M, v_l298)[1] / M.N, 1, "rad/s")
r["w_trab_l298_salida"] = ap(regimen_permanente(M, v_l298, tau_s / M.N)[1] / M.N, 1, "rad/s")
r["w_trab_tb_salida"] = ap(regimen_permanente(M, v_tb, tau_s / M.N)[1] / M.N, 1, "rad/s")
r["perdida_vel_l298"] = ap((1 - regimen_permanente(M, v_l298, tau_s / M.N)[1] / ww) * 100, 0, "%")
r["l298_pc_potencia"] = ap(2.55 * iw / (V * iw) * 100, 0, "%")
# Límite de corriente del DRV8833 con resistencia de sentido
for ilim in (1.5,):
    rs = 0.2 / ilim
    r["rsense_15"] = ap(rs, 3, "Ω")
    r["ilim_min_15"] = ap(0.16 / rs, 2, "A")
    r["ilim_max_15"] = ap(0.24 / rs, 2, "A")
    r["p_rsense_15"] = ap(ilim ** 2 * rs, 2, "W")
# Motor a 6 V con el DRV8833
i6, w6 = regimen_permanente(M, 6.0)
r["i_bloqueo_6v"] = f"{es(6.0 / M.R, 1)} A"
r["w_vacio_6v_salida"] = ap(w6 / M.N, 1, "rad/s")

# --- MCPWM ----------------------------------------------------------------
r["ticks_20k"] = "400"
r["paso_ciclo"] = f"{es(100 / 400, 2)} %"
r["paso_tension"] = f"{es(V / 400 * 1e3, 0)} mV"
r["tm_fraccion"] = f"{es(2 * 1e-6 / 50e-6 * 100, 0)} %"
r["tm_error_v"] = ap(V * 2 * 1e-6 / 50e-6, 2, "V")

# --- Rampa ----------------------------------------------------------------
def pico_rampa(tr):
    dt = 1e-5
    n = int((tr + 5 * c["tau_m"]) / dt)
    dd = simular(M, lambda t: V * min(t / tr, 1.0) if tr > 0 else V, dt, n)
    return dd["i"].max()


for tr, tag in ((0.1, "01"), (0.5, "05"), (1.0, "1")):
    r[f"i_pico_rampa_{tag}"] = ap(pico_rampa(tr) * 1e3, 0, "mA")
    # estimación: en la rampa ω sigue a la tensión; i ≈ i0 + J·N... en el eje del motor:
    # i ≈ (J/k)·dω/dt + i_vacío, con dω/dt ≈ (V/Tr)·k/(k² + R·b)
    est = M.J / M.k * (V / tr) * M.k / (M.k ** 2 + M.R * M.b) + i0
    r[f"i_est_rampa_{tag}"] = ap(est * 1e3, 0, "mA")
r["reduccion_rampa_05"] = ap(d["i"].max() / pico_rampa(0.5), 0, "veces")

# --- INA219 ----------------------------------------------------------------
for rs, tag in ((0.1, "01"), (0.05, "005")):
    r[f"ina_fondo_{tag}"] = ap(0.32 / rs, 1, "A")
    r[f"ina_res_{tag}"] = ap(10e-6 / rs * 1e3, 1, "mA")
    r[f"ina_fondo40_{tag}"] = ap(0.04 / rs, 1, "A")
r["ina_p_shunt_32"] = ap(3.2 ** 2 * 0.1, 2, "W")
r["ina_p_shunt_trab"] = ap(iw ** 2 * 0.1 * 1e3, 0, "mW")
r["ina_caida_trab"] = ap(iw * 0.1 * 1e3, 0, "mV")
r["ina_fmax"] = ap(1 / 532e-6 / 1e3, 2, "kHz")
r["ina_fmax_dos"] = ap(1 / (2 * 532e-6), 0, "Hz")
r["ina_periodos"] = ap(532e-6 / 50e-6, 1, "periodos")

# --- Ejercicios -------------------------------------------------------------
# 1: 6 V, R = 3 Ω, k = 0,01, b = 0
r["e1_ibloq"] = f"{es(6 / 3, 1)} A"
r["e1_par"] = f"{es(0.01 * 2 * 1e3, 0)} mN·m"
r["e1_w0"] = f"{es(6 / 0.01, 0)} rad/s"
r["e1_rpm"] = ap(rpm(600), 0, "rpm")
# 2: L = 2 mH, R = 3 Ω, J = 1e-6, k = 0,01, b = 0
r["e2_te"] = ap(2e-3 / 3 * 1e3, 3, "ms")
r["e2_tm"] = f"{es(1e-6 * 3 / 0.01 ** 2 * 1e3, 0)} ms"
r["e2_cociente"] = ap(30 / (2 / 3), 0)
# 9: bipolar d = 0,75
r["e10_vmed"] = f"{es((2 * 0.75 - 1) * 12, 0)} V"
r["e10_d_unipolar"] = f"{es(6 / 12 * 100, 0)} %"
r["e10_riz_bip"] = ap(2 * V * 0.75 * 0.25 / (M.L * 20e3), 2, "A")
r["e10_riz_uni"] = ap(rizado_corriente(M, V, 0.5, 20e3), 2, "A")
# 7: MCPWM a 25 kHz y 16 kHz con 8 MHz
r["e7_ticks_25"] = es(8e6 / 25e3, 0)
r["e7_paso_25"] = ap(100 / 320, 3, "%")
r["e7_ticks_16"] = es(8e6 / 16e3, 0)
r["e7_paso_16"] = f"{es(100 / 500, 1)} %"
# 11: tiempo muerto de 0,5 µs a 20 kHz
r["e11_frac"] = f"{es(2 * 0.5 / 50 * 100, 0)} %"
r["e11_err"] = ap(12 * 2 * 0.5 / 50, 2, "V")
# 13: arranque a 6 V del motor ejemplo (escalón)
d6 = simular(M, 6.0, 1e-5, 3000)
r["e13_pico_6v"] = ap(d6["i"].max(), 2, "A")
# 14: identificación: bloqueado a 1 V mide 0,48 A; vacío a 12 V mide 31 mA y 5650 rpm
R_med = 1.0 / 0.48
w_med = 5650 * 2 * math.pi / 60
k_med = (12 - R_med * 0.031) / w_med
r["e14_R"] = ap(R_med, 2, "Ω")
r["e14_w"] = ap(w_med, 1, "rad/s")
r["e14_k"] = ap(k_med * 1e3, 2, "× 10⁻³ V·s/rad")
r["e14_b"] = ap(k_med * 0.031 / w_med * 1e6, 2, "× 10⁻⁶ N·m·s/rad")
r["e14_rpmv"] = ap(1 / k_med * 60 / (2 * math.pi), 0, "rpm/V")
# 16: corriente de frenado desde la velocidad en vacío
r["e16_i"] = ap(M.k * w0 / M.R, 2, "A")
# 15: τm de una medida: 63 % en 11 ms
r["e15_J"] = ap(0.011 * (k_med ** 2 + R_med * k_med * 0.031 / w_med) / R_med * 1e6, 2, "× 10⁻⁶ kg·m²")

print(json.dumps(r, ensure_ascii=False))
