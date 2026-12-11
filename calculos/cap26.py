"""Capítulo 26 — números calculados: encoder, medida de velocidad, PID, Ziegler-Nichols,
anti-windup, cascada y telemetría.

Hipótesis (las mismas que el texto):
- Motor de ejemplo MOTOR_EJEMPLO de repo/python/control/motor.py (capítulo 25): R = 2 Ω, L = 1,5 mH,
  k = 0,02 V·s/rad, J = 2·10⁻⁶ kg·m², b = 10⁻⁶ N·m·s/rad, reductora 30:1, 12 V.
- Encoder de 11 pulsos por vuelta del motor en cada canal, leído en x4: 11·4·30 = 1320 cuentas por vuelta de salida.
- Lazo a 1 kHz y velocidad por diferencia sobre una ventana de 10 periodos.
Fuentes de datos del chip: PCNT_LL_MAX_LIM = SHRT_MAX en hal/pcnt_ll.h de ESP-IDF 5.5 (contador de 16 bits con signo).
Imprime un único JSON {clave: texto ya formateado}.
"""
import json
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "python"))

from control.motor import MOTOR_EJEMPLO as M, constantes_tiempo, regimen_permanente  # noqa: E402
from control.pid import (PID, PIDIncremental, ganancia_ultima, metricas,  # noqa: E402
                         simular_cascada, simular_velocidad, ziegler_nichols)


def es(x, dec=1):
    return f"{x:.{dec}f}".replace(".", ",").replace("-", "−")


def miles(n):
    return f"{n:,.0f}".replace(",", " ")


r = {}
PPR, X, N = 11, 4, int(M.N)
CPR = PPR * X * N
FLANCOS_A = PPR * N
DT = 1e-3
W = 10
r["cpr"] = miles(CPR)
r["cpr_motor"] = str(PPR * X)
r["flancos_a"] = str(FLANCOS_A)
r["res_grados"] = f"≈ {es(360 / CPR, 2)}°"
r["res_grados_x1"] = f"≈ {es(360 / FLANCOS_A, 2)}°"

# --- Velocidad máxima y frecuencia de flancos ---------------------------------
w_max = regimen_permanente(M, M.V_nom)[1] / M.N
r["w_max"] = f"≈ {es(w_max, 1)} rad/s"
r["w_max_rpm"] = f"≈ {es(w_max * 60 / (2 * math.pi), 0)} rpm"
r["w_max_vps"] = f"≈ {es(w_max / (2 * math.pi), 2)} vueltas/s"
f_cuentas = CPR * w_max / (2 * math.pi)
r["f_cuentas_max"] = f"≈ {miles(f_cuentas)} cuentas/s"
r["t_entre_cuentas"] = f"≈ {es(1e6 / f_cuentas, 0)} µs"
r["f_a_max"] = f"≈ {miles(FLANCOS_A * w_max / (2 * math.pi))} Hz"

# --- Contador PCNT --------------------------------------------------------------
LIMITE = 30000
r["pcnt_limite"] = miles(LIMITE)
r["pcnt_vueltas_limite"] = f"≈ {es(LIMITE / CPR, 1)} vueltas"
r["pcnt_t_limite"] = f"≈ {es(LIMITE / f_cuentas, 1)} s"
vueltas_int32 = 2**31 / CPR
r["int32_vueltas"] = f"≈ {es(vueltas_int32 / 1e6, 2)} millones de vueltas"
r["int32_horas"] = f"≈ {es(vueltas_int32 / (w_max / (2 * math.pi)) / 3600, 0)} h"

# --- Medida de velocidad --------------------------------------------------------
paso_w = lambda ventana: 2 * math.pi / (CPR * ventana * DT)
r["res_w_1"] = f"≈ {es(paso_w(1), 2)} rad/s"
r["res_w_10"] = f"≈ {es(paso_w(10), 3)} rad/s"
r["res_w_1_pc"] = f"≈ {es(paso_w(1) / w_max * 100, 0)} %"
r["res_w_10_pc"] = f"≈ {es(paso_w(10) / w_max * 100, 1)} %"
r["retardo_10"] = f"{es(W * DT / 2 * 1e3, 0)} ms"
r["err_dif_1rad"] = f"≈ {es(paso_w(10) / 1.0 * 100, 0)} %"
for w in (1.0, 10.0):
    dt_a = 2 * math.pi / (FLANCOS_A * w)
    r[f"dt_a_{int(w)}"] = f"≈ {es(dt_a * 1e3, 2)} ms"
    r[f"err_per_{int(w)}_1us"] = f"≈ {es(1e-6 / dt_a * 100, 3)} %"
    r[f"err_per_{int(w)}_5us"] = f"≈ {es(5e-6 / dt_a * 100, 2)} %"
    r[f"err_dif_{int(w)}"] = f"≈ {es(paso_w(10) / w * 100, 1)} %"
dt_a_max = 2 * math.pi / (FLANCOS_A * w_max)
r["dt_a_wmax"] = f"≈ {es(dt_a_max * 1e6, 0)} µs"
r["err_per_wmax_5us"] = f"≈ {es(5e-6 / dt_a_max * 100, 2)} %"
# Velocidad en la que los dos errores relativos se igualan: paso/w = δt·FLANCOS·w/(2π)
for dtj in (1e-6, 5e-6):
    w_cruce = math.sqrt(paso_w(10) * 2 * math.pi / (dtj * FLANCOS_A))
    r[f"w_cruce_{int(dtj * 1e6)}us"] = f"≈ {es(w_cruce, 0)} rad/s"
r["w_min_100ms"] = f"≈ {es(2 * math.pi / (FLANCOS_A * 0.1), 2)} rad/s"
r["dt_a_05"] = f"≈ {es(2 * math.pi / (FLANCOS_A * 0.5) * 1e3, 0)} ms"

# --- Planta y PID ---------------------------------------------------------------
c = constantes_tiempo(M)
K = (M.k / M.N) / (M.k**2 + M.R * M.b)        # ganancia estática ω_salida / v
r["K_planta"] = f"≈ {es(K, 2)} (rad/s)/V"
r["tau_m"] = f"≈ {es(c['tau_m'] * 1e3, 1)} ms"
r["tau_e"] = f"{es(c['tau_e'] * 1e3, 2)} ms"
tf = 0.005
r["alfa_tf"] = f"≈ {es(tf / (tf + DT), 3)}"
r["tf_corte"] = f"≈ {es(1 / (2 * math.pi * tf), 0)} Hz"
KP, KI = 0.6, 40.0
r["kp"] = es(KP, 1)
r["ki"] = es(KI, 0)
r["ti_manual"] = f"{es(KP / KI * 1e3, 0)} ms"
r["ki_dt"] = f"{es(KI * DT, 2)} V"
r["kp_10"] = f"{es(KP * 10, 0)} V"
for kp in (0.3, 0.6, 1.2):
    e_ss = 1 / (1 + kp * K)
    r[f"ess_p_{str(kp).replace('.', '')}"] = f"≈ {es(e_ss * 100, 0)} %"

for ventana in (1, 10):
    ku, tu = ganancia_ultima(M, DT, ventana)
    r[f"ku_{ventana}"] = f"≈ {es(ku, 2)} V·s/rad"
    r[f"tu_{ventana}"] = f"≈ {es(tu * 1e3, 1)} ms"
ku, tu = ganancia_ultima(M, DT, W)
kp_zn, ki_zn, _ = ziegler_nichols(ku, tu, "PI")
r["zn_pi_kp"] = f"≈ {es(kp_zn, 2)}"
r["zn_pi_ki"] = f"≈ {es(ki_zn, 0)}"
r["zn_pi_ti"] = f"≈ {es(kp_zn / ki_zn * 1e3, 1)} ms"
kp_d, ki_d, kd_d = ziegler_nichols(ku, tu, "PID")
r["zn_pid_kp"] = f"≈ {es(kp_d, 2)}"
r["zn_pid_ki"] = f"≈ {es(ki_d, 0)}"
r["zn_pid_kd"] = f"≈ {es(kd_d * 1e3, 2)}·10⁻³"
r["zn_pid_td"] = f"≈ {es(tu / 8 * 1e3, 2)} ms"


def escalon(v, t0=0.01):
    return lambda t: v if t >= t0 else 0.0


def met(ctrl, ref=10.0, cpr=None, t=0.6, **kw):
    d = simular_velocidad(M, ctrl, escalon(ref), t, DT, ventana=W, cuentas_por_vuelta=cpr, **kw)
    return metricas(d["t"], d["w"], ref, 0.01), d


m_man, _ = met(PID(KP, KI, 0, DT, -12, 12))
m_man_q, d_q = met(PID(KP, KI, 0, DT, -12, 12), cpr=CPR)
m_zn, _ = met(PID(kp_zn, ki_zn, 0, DT, -12, 12))
m_znd, _ = met(PID(kp_d, ki_d, kd_d, DT, -12, 12, tf=tf))
r["man_sobre"] = f"≈ {es(m_man['sobreoscilacion'], 1)} %"
r["man_sobre_q"] = f"≈ {es(m_man_q['sobreoscilacion'], 1)} %"
r["man_subida"] = f"≈ {es(m_man['subida'] * 1e3, 0)} ms"
r["man_estab"] = f"≈ {es(m_man['establecimiento'] * 1e3, 0)} ms"
r["zn_sobre"] = f"≈ {es(m_zn['sobreoscilacion'], 0)} %"
r["zn_estab"] = f"≈ {es(m_zn['establecimiento'] * 1e3, 0)} ms"
r["znd_sobre"] = f"≈ {es(m_znd['sobreoscilacion'], 0)} %"
u_q = d_q["u"][d_q["t"] > 0.3]
r["ruido_u_q"] = f"≈ {es(u_q.max() - u_q.min(), 2)} V"

# --- Anti-windup: eje frenado entre 0,2 y 0,5 s ---------------------------------------
frenazo = lambda t: 3.0 if 0.2 <= t < 0.5 else 0.0
res = {}
for nombre, ctrl in (("no", PID(KP, KI, 0, DT, -12, 12, antiwindup="no")),
                     ("cond", PID(KP, KI, 0, DT, -12, 12, antiwindup="condicional")),
                     ("retro", PID(KP, KI, 0, DT, -12, 12, antiwindup="retrocalculo")),
                     ("inc", PIDIncremental(KP, KI, 0, DT, -12, 12))):
    d = simular_velocidad(M, ctrl, 10.0, 1.0, DT, ventana=W, tau_carga=frenazo)
    tras = d["t"] >= 0.5
    res[nombre] = d
    r[f"aw_{nombre}_pico"] = f"≈ {es(d['w'][tras].max(), 1)} rad/s"
    r[f"aw_{nombre}_sat"] = f"≈ {es((d['u'] >= 12.0).sum() * DT * 1e3, 0)} ms"
w_frenado = res["no"]["w"][(res["no"]["t"] > 0.45) & (res["no"]["t"] < 0.5)].mean()
r["aw_w_frenado"] = f"≈ {es(w_frenado, 1)} rad/s"
integral_final = KI * (10.0 - w_frenado) * 0.3
r["aw_integral"] = f"≈ {es(integral_final, 0)} V"
r["par_frenazo"] = "3 N·m"
r["par_bloqueo_salida"] = f"≈ {es(M.k * M.V_nom / M.R * M.N, 1)} N·m"

# --- Carga constante: P frente a PI ----------------------------------------------------
carga = 0.05
dp = simular_velocidad(M, PID(KP, 0, 0, DT, -12, 12), 10.0, 0.6, DT, ventana=W, tau_carga=carga)
dpi = simular_velocidad(M, PID(KP, KI, 0, DT, -12, 12), 10.0, 0.6, DT, ventana=W, tau_carga=carga)
r["carga_p_w"] = f"≈ {es(dp['w'][-100:].mean(), 2)} rad/s"
r["carga_pi_w"] = f"≈ {es(dpi['w'][-100:].mean(), 2)} rad/s"
r["p_sola_w"] = f"≈ {es(10 * KP * K / (1 + KP * K), 2)} rad/s"

# --- Cascada ------------------------------------------------------------------------
cp = PID(20.0, 0, 0, 5e-3, -15, 15)
cv = PID(0.3, 7.5, 0, 1e-3, -3, 3)
cc = PID(1.5, 2000.0, 0, 1e-4, -12, 12)
d = simular_cascada(M, cp, cv, cc, escalon(3.0), 1.0, 1e-4)
mc = metricas(d["t"], d["theta"], 3.0, 0.01)
r["casc_sobre"] = f"≈ {es(mc['sobreoscilacion'], 1)} %"
r["casc_estab"] = f"≈ {es(mc['establecimiento'] * 1e3, 0)} ms"
r["casc_i_max"] = f"≈ {es(abs(d['i']).max(), 2)} A"
r["casc_w_max"] = f"≈ {es(abs(d['w']).max(), 1)} rad/s"
r["casc_cor_ti"] = f"{es(1.5 / 2000 * 1e3, 2)} ms"
r["casc_cor_tc"] = f"{es(M.L / 1.5 * 1e3, 0)} ms"
r["acel_por_amperio"] = f"≈ {es(M.k / (M.J * M.N), 0)} (rad/s²)/A"
r["kp_pos_tau"] = f"{es(1 / 20 * 1e3, 0)} ms"

# Límite de corriente con el modelo (proyecto 26c), a 10 rad/s de salida
w_m = 10.0 * M.N
fcem = M.k * w_m
r["lim_fcem_10"] = f"{es(fcem, 1)} V"
r["lim_umin_10"] = f"{es(fcem - M.R * 2.0, 1)} V"
r["lim_umax_10"] = f"{es(fcem + M.R * 2.0, 1)} V"
r["lim_banda"] = f"{es(M.R * 2.0, 1)} V"

# --- Telemetría ---------------------------------------------------------------------
bytes_linea = len("123,10.000,9.8765,5.432,38\n")
r["bytes_linea"] = str(bytes_linea)
caudal = bytes_linea * 1000
r["caudal_tel"] = f"≈ {es(caudal / 1e3, 0)} kB/s"
for baud in (115200, 921600):
    cap = baud / 10           # 8N1: 10 bits por byte
    r[f"cap_{baud}"] = f"≈ {es(cap / 1e3, 1)} kB/s"
    r[f"uso_{baud}"] = f"≈ {es(caudal / cap * 100, 0)} %"
r["ina_conv"] = "532 µs"
r["ina_f_max"] = f"≈ {es(1 / 532e-6 / 1e3, 2)} kHz"

# --- Soluciones de los ejercicios ---------------------------------------------------
cpr1 = 7 * 4 * 50
r["e1_cpr"] = miles(cpr1)
r["e1_res"] = f"≈ {es(360 / cpr1, 3)}°"
r["e1_x1"] = f"≈ {es(360 / (7 * 50), 2)}°"
paso20 = 2 * math.pi / (CPR * 0.020)
r["e2_paso"] = f"≈ {es(paso20, 3)} rad/s"
r["e2_err"] = f"≈ {es(paso20 / 5 * 100, 1)} %"
dt3 = 2 * math.pi / (FLANCOS_A * 2.0)
r["e3_dt"] = f"≈ {es(dt3 * 1e3, 2)} ms"
r["e3_err"] = f"≈ {es(2e-6 / dt3 * 100, 3)} %"
r["e4_t_cuarto"] = f"≈ {es(LIMITE / (f_cuentas / 4), 1)} s"
# Ejercicio 5: PI posicional e incremental con e = 10, 8, 6
integ, u_inc, e_prev = 0.0, 0.0, 0.0
for j, e in enumerate((10.0, 8.0, 6.0), 1):
    integ += KI * DT * e
    p_ = KP * e
    du = KP * (e - e_prev) + KI * DT * e
    u_inc += du
    e_prev = e
    r[f"e5_p{j}"] = f"{es(p_, 2)} V"
    r[f"e5_i{j}"] = f"{es(integ, 2)} V"
    r[f"e5_u{j}"] = f"{es(p_ + integ, 2)} V"
    r[f"e5_du{j}"] = f"{es(du, 2)} V"
    r[f"e5_uinc{j}"] = f"{es(u_inc, 2)} V"
a6 = tf / (tf + DT)
d6 = -0.01 * (1 - a6) * paso_w(10) / DT
for j in range(1, 4):
    r[f"e6_d{j}"] = f"≈ {es(d6 * a6 ** (j - 1), 3)} V"
r["e6_sin"] = f"≈ {es(-0.01 * paso_w(10) / DT, 2)} V"
for kp in (0.3, 0.6, 1.2):
    r[f"e7_w_{str(kp).replace('.', '')}"] = f"≈ {es(10 * kp * K / (1 + kp * K), 2)} rad/s"
r["e8_integral"] = f"≈ {es(KI * (10 - 3.3) * 0.3, 0)} V"
r["e8_sobra"] = f"≈ {es(KI * (10 - 3.3) * 0.3 - 6, 0)} V"
r["e8_ritmo"] = f"≈ {es(KI * (19.9 - 10), 0)} V/s"
r["e8_t"] = f"≈ {es((KI * (10 - 3.3) * 0.3 - 6) / (KI * (19.9 - 10)) * 1e3, 0)} ms"
ku9, tu9 = 2.80, 20.7e-3
r["e9_p_kp"] = es(0.5 * ku9, 2)
r["e9_pi_kp"] = es(0.45 * ku9, 2)
r["e9_pi_ti"] = f"{es(tu9 / 1.2 * 1e3, 2)} ms"
r["e9_pi_ki"] = f"≈ {es(0.45 * ku9 / (tu9 / 1.2), 1)}"
r["e9_pid_kp"] = es(0.6 * ku9, 2)
r["e9_pid_ti"] = f"{es(tu9 / 2 * 1e3, 2)} ms"
r["e9_pid_td"] = f"≈ {es(tu9 / 8 * 1e3, 2)} ms"
r["e9_pid_ki"] = f"≈ {es(0.6 * ku9 / (tu9 / 2), 1)}"
r["e9_pid_kd"] = f"≈ {es(0.6 * ku9 * tu9 / 8 * 1e3, 2)}·10⁻³"
r["e10_v"] = f"{es(6 * 10.5 / 12, 2)} V"
r["e10_u"] = f"≈ {es(6 * 12 / 10.5, 2)} V"
cap115 = 115200 / 10
max_lineas = 0.8 * cap115 / bytes_linea
diezmo = math.ceil(1000 / max_lineas)
r["e11_max_lineas"] = f"≈ {es(max_lineas, 0)} líneas/s"
r["e11_diezmo"] = str(diezmo)
r["e11_uso"] = f"≈ {es(bytes_linea * 1000 / diezmo / cap115 * 100, 0)} %"
ventana12 = 2 * math.pi / (CPR * 0.1)
r["e12_ventana"] = f"≈ {es(ventana12 * 1e3, 1)} ms"
r["e12_retardo"] = f"≈ {es(ventana12 / 2 * 1e3, 1)} ms"
r["e12_cpr"] = f"≈ {miles(2 * math.pi / (0.1 * 0.010))}"
fcem13 = M.k * 5 * M.N
r["e13_fcem"] = f"{es(fcem13, 1)} V"
r["e13_umin"] = f"{es(fcem13 - M.R * 2, 1)} V"
r["e13_umax"] = f"{es(fcem13 + M.R * 2, 1)} V"
r["e13_i_real"] = f"≈ {es(M.R * 2 / 2.4, 2)} A"
r["e13_i_frio"] = f"{es(M.R * 2 / 1.6, 1)} A"
r["e15_salto"] = f"≈ {es(KP * paso_w(1), 2)} V"

print(json.dumps(r, ensure_ascii=False))
