"""Capítulo 30 — números calculados: robot de equilibrio (péndulo invertido sobre ruedas).

Hipótesis (las mismas que el texto): ROBOT_EQUILIBRIO de repo/python/robot/pendulo.py.
Cuerpo de 0,80 kg con el centro de masas a 7 cm del eje e inercia propia 3·10⁻³ kg·m²;
dos ruedas de 65 mm (60 g las dos); dos motorreductores MOTOR_EJEMPLO (capítulo de motores
DC: R = 2 Ω, k = 0,02 V·s/rad, J = 2·10⁻⁶ kg·m², reductora 30:1); batería de 12 V; IMU a 10 cm.
Imprime un único JSON {clave: texto ya formateado}.
"""
import json
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "python"))

import numpy as np  # noqa: E402

from robot.pendulo import (G, ROBOT_EQUILIBRIO as P, Cascada, ImuSimulada, Lqr, ganancia_lqr,  # noqa: E402
                           linealizar, polo_pendulo_simple, polos_cascada, polos_lqr, se_cae, simular)


def es(x, dec=1):
    return f"{x:.{dec}f}".replace(".", ",").replace("-", "−")


def casc(**k):
    g = dict(kp_a=80.0, kd_a=10.0, kp_v=0.8, ki_v=0.8)
    g.update(k)
    return Cascada(**g)


r = {}
m = P.motor
r["J_red"] = f"≈ {es(P.J_red * 1e3, 1)}·10⁻³ kg·m²"
r["J_red_masa"] = f"≈ {es(P.J_red / P.r ** 2, 1)} kg"
r["Ml2"] = f"≈ {es(P.M * P.l ** 2 * 1e3, 1)}·10⁻³ kg·m²"
r["par_bloqueo"] = f"≈ {es(2 * m.N * m.k * P.V_bat / m.R, 1)} N·m"
r["par_grav_5"] = f"≈ {es(P.M * G * P.l * math.sin(math.radians(5)), 3)} N·m"
r["par_grav_30"] = f"≈ {es(P.M * G * P.l * math.sin(math.radians(30)), 2)} N·m"
A, B = linealizar(P)
lam = np.sort(np.linalg.eigvals(A).real)
r["polo_inestable"] = f"≈ {es(lam[-1], 2)} s⁻¹"
r["polo_estable"] = f"≈ {es(lam[1], 2)} s⁻¹"
r["polo_rapido"] = f"≈ {es(lam[0], 1)} s⁻¹"
r["polo_simple"] = f"≈ {es(polo_pendulo_simple(P), 2)} s⁻¹"
r["polo_masa_puntual"] = f"≈ {es(math.sqrt(G / P.l), 1)} s⁻¹"
r["tau_puntual"] = f"≈ {es(1 / math.sqrt(G / P.l) * 1e3, 0)} ms"
r["cambio_polo"] = f"≈ {es((1 - lam[-1] / polo_pendulo_simple(P)) * 100, 0)} %"
r["t_duplica"] = f"≈ {es(math.log(2) / lam[-1] * 1e3, 0)} ms"
r["t_e"] = f"≈ {es(1 / lam[-1] * 1e3, 0)} ms"
r["a33"] = f"≈ {es(A[3, 2], 0)}"
r["b3"] = f"≈ {es(B[3, 0], 1)} rad/(s²·V)"
r["b2"] = f"≈ {es(B[2, 0], 2)} m/(s²·V)"
r["a31"] = f"≈ {es(A[3, 1], 1)} s⁻²"
# Frecuencia del lazo
r["muestras_por_te"] = f"≈ {es(1 / lam[-1] / 0.002, 0)}"
polos500 = polos_cascada(casc())
r["rho_500"] = f"{es(np.abs(polos500).max(), 4)}"
s_c = np.log(polos500.astype(complex)) / 0.002
r["tau_lento"] = f"≈ {es(-1 / s_c.real.max(), 2)} s"
fs = []
for f in (500, 200, 100, 80, 60, 50, 40):
    c = casc(dt=1 / f, divisor=max(1, round(f / 100)))
    fs.append((f, np.abs(polos_cascada(c, dt=1 / f)).max()))
lo, hi = 40.0, 100.0
for _ in range(40):
    mid = (lo + hi) / 2
    c = casc(dt=1 / mid, divisor=1)
    if np.abs(polos_cascada(c, dt=1 / mid)).max() < 1:
        hi = mid
    else:
        lo = mid
r["f_min"] = f"≈ {es(hi, 0)} Hz"
for f, rho in fs:
    r[f"rho_{f}"] = es(rho, 3)
# Retardo: periodos completos de retraso que aguanta a 500 Hz
n_ret = 0
while np.abs(polos_cascada(casc(), retardo=n_ret + 1)).max() < 1 and n_ret < 200:
    n_ret += 1
r["retardo_max"] = f"{n_ret} periodos ({es(n_ret * 2, 0)} ms)"
# LQR
K = ganancia_lqr()
for i, nombre in enumerate(("x", "th", "v", "dth")):
    r[f"K_{nombre}"] = es(K[0, i], 2)
r["rho_lqr"] = es(np.abs(polos_lqr(K)).max(), 4)
r["lqr_thref_v"] = es(-K[0, 2] / K[0, 1], 2)
# Simulaciones
for nombre, ctrl in (("casc", casc), ("lqr", lambda: Lqr(ganancia_lqr()))):
    d = simular(ctrl(), 4.0, th0_grados=5.0)
    th = np.degrees(d["th"])
    fuera = np.nonzero(np.abs(th) > 0.5)[0]
    r[f"{nombre}_t05"] = f"≈ {es(d['t'][fuera[-1] + 1], 2)} s"
    r[f"{nombre}_xmax"] = f"≈ {es(np.abs(d['x']).max() * 100, 1)} cm"
    r[f"{nombre}_umax"] = f"≈ {es(np.abs(d['u']).max(), 1)} V"
    r[f"{nombre}_thmin"] = f"≈ {es(th.min(), 1)}°"
    lo, hi = 5.0, 60.0
    for _ in range(25):
        mid = (lo + hi) / 2
        dd = simular(ctrl(), 4.0, th0_grados=mid)
        lo, hi = (mid, hi) if not se_cae(dd, 4.0) else (lo, mid)
    r[f"{nombre}_ang_max"] = f"≈ {es(lo, 0)}°"
# IMU
imu = ImuSimulada(tau=0.5, sesgo=math.radians(1.0), ruido_giro=math.radians(0.1), ruido_acel=0.05)
d = simular(casc(), 6.0, imu=imu)
t = d["t"] > 3
r["imu_desvio"] = f"≈ {es(np.degrees(np.mean(d['th_est'][t] - d['th'][t])), 2)}°"
r["imu_bt"] = f"{es(1.0 * 0.5, 2)}°"
r["acel_error_1"] = f"≈ {es(math.degrees(math.atan(1.0 / G)), 1)}°"
r["alfa_500"] = es(0.5 / (0.5 + 0.002), 4)
r["f_cruce"] = f"≈ {es(1 / (2 * math.pi * 0.5), 2)} Hz"
# Empujón y velocidad
d = simular(casc(), 5.0, th0_grados=0.0, empujon=(1.0, 0.1, 3.0))
r["emp_impulso"] = f"{es(3.0 * 0.1, 1)} N·s"
r["emp_xmax"] = f"≈ {es(np.abs(d['x']).max() * 100, 0)} cm"
r["emp_thmax"] = f"≈ {es(np.degrees(np.abs(d['th']).max()), 1)}°"
d = simular(casc(), 5.0, th0_grados=0.0, v_ref=lambda t: 0.3 if t > 1 else 0.0)
r["vel_vmin"] = f"≈ {es(d['v'][d['t'] > 1].min(), 2)} m/s"
r["vel_xmin"] = f"≈ {es(d['x'][d['t'] > 1].min() * 1000, 1)} mm"
r["vel_thmin"] = f"≈ {es(np.degrees(d['th'][d['t'] > 1]).min(), 1)}°"
r["vel_thmax"] = f"≈ {es(np.degrees(d['th']).max(), 1)}°"
r["incl_a"] = f"≈ {es(math.degrees(math.atan(0.5 / G)), 1)}°"
# Bus I2C del MPU6050: 14 bytes de datos + dirección y registro, 9 bits por byte a 400 kHz
bits = (1 + 1 + 1 + 14) * 9 + 4
r["i2c_us"] = f"≈ {es(bits / 400e3 * 1e6, 0)} µs"
r["i2c_frac"] = f"≈ {es(bits / 400e3 / 0.002 * 100, 0)} %"
# Telemetría por WebSocket
r["ws_bytes"] = "≈ 40"
r["ws_caudal"] = f"≈ {es(40 * 50 / 1000, 0)} kB/s"
# --- Ejercicios -------------------------------------------------------------------------------
from dataclasses import replace  # noqa: E402
from control.motor import MOTOR_EJEMPLO  # noqa: E402

for l1, nom in ((0.12, "12"), (0.48, "48")):
    lam1 = math.sqrt(G / l1)
    r[f"e1_lam_{nom}"] = f"≈ {es(lam1, 2)} s⁻¹"
    r[f"e1_t10_{nom}"] = f"≈ {es(math.log(10) / lam1 * 1e3, 0)} ms"
r["e2_lam"] = f"≈ {es(math.sqrt(1 * G * 0.09 / (1 * 0.09 ** 2 + 4e-3)), 2)} s⁻¹"
r["e2_lam_p"] = f"≈ {es(math.sqrt(G / 0.09), 2)} s⁻¹"
jr = 2 * 3e-6 * 50 ** 2
r["e3_jred"] = f"{es(jr * 1e3, 0)}·10⁻³ kg·m²"
r["e3_masa"] = f"≈ {es(jr / 0.04 ** 2, 1)} kg"
r["e4_par"] = f"≈ {es(P.M * G * P.l * math.sin(math.radians(10)), 3)} N·m"
r["e4_frac"] = f"≈ {es(P.M * G * P.l * math.sin(math.radians(10)) / 7.2 * 100, 1)} %"
r["e5_err"] = f"≈ {es(math.degrees(math.atan(1.5 / G)), 1)}°"
r["e5_frac"] = f"≈ {es((1 - math.exp(-0.2 / 0.5)) * 100, 0)} %"
r["e5_llega"] = f"≈ {es(math.degrees(math.atan(1.5 / G)) * (1 - math.exp(-0.2 / 0.5)), 1)}°"
r["e6_alfa"] = es(0.8 / (0.8 + 0.002), 4)
r["e6_fc"] = f"≈ {es(1 / (2 * math.pi * 0.8), 2)} Hz"
r["e6_desvio"] = f"{es(0.6 * 0.8, 2)}°"
a7 = G * math.tan(math.radians(4))
r["e7_a"] = f"≈ {es(a7, 2)} m/s²"
r["e7_v"] = f"≈ {es(a7 * 1.5, 2)} m/s"
r["e7_x"] = f"≈ {es(a7 * 1.5 ** 2 / 2, 2)} m"
r["e8_thref"] = f"{es(0.8 * 0.25, 2)} rad"
r["e8_thref_g"] = f"≈ {es(math.degrees(0.8 * 0.25), 1)}°"
r["e8_lim"] = f"{es(math.degrees(0.1396), 1)}°"
r["e8_u"] = f"≈ {es(-80 * 0.1396, 1)} V"
s9 = np.array([0.02, math.radians(1), 0.05, 0.0])
K9 = np.array([-4.17, -51.74, -38.08, -5.57])
terms = -K9 * s9
r["e9_tx"] = f"≈ {es(terms[0], 3)} V"
r["e9_tth"] = f"≈ {es(terms[1], 3)} V"
r["e9_tv"] = f"≈ {es(terms[2], 3)} V"
r["e9_u"] = f"≈ {es(terms.sum(), 2)} V"
r["e10_m55"] = f"≈ {es(55 / lam[-1], 1)}"
r["e10_m500"] = f"≈ {es(500 / lam[-1], 0)}"
r["e10_f500"] = f"{es(1000e-6 / 0.002 * 100, 0)} %"
r["e10_f1k"] = f"{es(1000e-6 / 0.001 * 100, 0)} %"
r["e11_50"] = f"{es(40 * 50 / 1000, 0)} kB/s"
r["e11_500"] = f"{es(40 * 500 / 1000, 0)} kB/s"
r["e11_500_kbit"] = f"{es(40 * 500 * 8 / 1000, 0)} kbit/s"
pa = replace(P, l=0.12)
la = np.sort(np.linalg.eigvals(linealizar(pa)[0]).real)[-1]
pb = replace(P, motor=replace(MOTOR_EJEMPLO, N=50.0))
lb = np.sort(np.linalg.eigvals(linealizar(pb)[0]).real)[-1]
r["e12_a"] = f"≈ {es(la, 2)} s⁻¹"
r["e12_b"] = f"≈ {es(lb, 2)} s⁻¹"
r["e12_a_estable"] = "sí" if np.abs(polos_cascada(casc(), pa)).max() < 1 else "no"
r["e12_b_estable"] = "sí" if np.abs(polos_cascada(casc(), pb)).max() < 1 else "no"
for kp in (60, 80, 120):
    lo, hi = 2.0, 60.0
    for _ in range(20):
        mid = (lo + hi) / 2
        dd = simular(casc(kp_a=float(kp)), 4.0, th0_grados=mid)
        lo, hi = (mid, hi) if not se_cae(dd, 4.0) else (lo, mid)
    r[f"e13_{kp}"] = f"≈ {es(lo, 0)}°"
print(json.dumps(r, ensure_ascii=False, indent=1))
