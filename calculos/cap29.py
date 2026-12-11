"""Capítulo 29 — números calculados: cinemática diferencial, odometría y sus errores,
pure pursuit, seguidor de línea, frenada ante obstáculos y lazo de ruedas a 200 Hz.

Hipótesis (las mismas que el texto):
- Robot de ejemplo ROBOT_EJEMPLO de repo/python/robot/diferencial.py: ruedas de 65 mm
  (r = 32,5 mm), vía b = 150 mm, encoder de 1320 cuentas por vuelta de rueda y tope de
  19,9 rad/s por rueda (el motorreductor del capítulo de encoders y PID a 12 V).
- Deslizamiento aleatorio de cada rueda con desviación k·√|ds|, k = 0,002 m^½ (supuesto).
- Regleta de 5 sensores IR a 15 mm, 60 mm por delante del eje; línea de 19 mm.
Imprime un único JSON {clave: texto ya formateado}.
"""
import json
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "python"))

import numpy as np  # noqa: E402

from control.motor import MOTOR_EJEMPLO as M  # noqa: E402
from control.pid import PID, ganancia_ultima, metricas, simular_velocidad  # noqa: E402
from robot.diferencial import ROBOT_EJEMPLO as RB, ruedas_desde_cuerpo  # noqa: E402
from robot.persecucion import PurePursuit, curvatura, error_lateral  # noqa: E402
from robot.seguidor import ControlLinea, LineaCircular, Regleta, amortiguamiento, kp_critico, simular_seguidor  # noqa: E402
from robot.simulador import Errores, montecarlo_recta, ordenes_cuadrado, sigmas_teoricas, simular  # noqa: E402


def es(x, dec=1):
    return f"{x:.{dec}f}".replace(".", ",").replace("-", "−")


r = {}
# --- Geometría y cinemática ------------------------------------------------------
paso = 2 * math.pi * RB.radio / RB.cuentas_vuelta
r["mm_por_cuenta"] = f"≈ {es(paso * 1e3, 3)} mm"
r["giro_por_cuenta"] = f"≈ {es(math.degrees(paso / RB.via), 3)}°"
r["v_max"] = f"≈ {es(RB.radio * RB.w_rueda_max, 2)} m/s"
r["w_max_sitio"] = f"≈ {es(2 * RB.radio * RB.w_rueda_max / RB.via, 1)} rad/s"
wi, wd = ruedas_desde_cuerpo(0.2, 1.0)
r["ej_wi"] = f"≈ {es(wi, 2)} rad/s"
r["ej_wd"] = f"≈ {es(wd, 2)} rad/s"
r["ej_radio"] = f"{es(0.2 / 1.0, 2)} m"
wi2, wd2 = ruedas_desde_cuerpo(0.5, 4.0)
r["sat_wd"] = f"≈ {es(wd2, 1)} rad/s"
f = RB.w_rueda_max / max(abs(wi2), abs(wd2))
r["sat_v"] = f"≈ {es(0.5 * f, 2)} m/s"
r["sat_w"] = f"≈ {es(4.0 * f, 2)} rad/s"

# --- Lazo de ruedas a 200 Hz -------------------------------------------------------
r["res_w_200"] = f"≈ {es(2 * math.pi / (RB.cuentas_vuelta * 4 * 0.005), 2)} rad/s"
r["res_v_200"] = f"≈ {es(RB.radio * 2 * math.pi / (RB.cuentas_vuelta * 4 * 0.005) * 1e3, 1)} mm/s"
ku, tu = ganancia_ultima(M, 0.005, 4)
r["ku_200"] = f"≈ {es(ku, 2)} V·s/rad"
r["tu_200"] = f"≈ {es(tu * 1e3, 0)} ms"
c = PID(0.4, 15, 0, 0.005, -12, 12)
d = simular_velocidad(M, c, 10.0, 0.6, 0.005, ventana=4, cuentas_por_vuelta=1320)
m = metricas(d["t"], d["w"], 10.0)
r["rueda_subida"] = f"≈ {es(m['subida'] * 1e3, 0)} ms"
r["rueda_estab"] = f"≈ {es(m['establecimiento'] * 1e3, 0)} ms"
r["rueda_sobre"] = f"≈ {es(m['sobreoscilacion'], 1)} %"

# --- Errores sistemáticos ------------------------------------------------------------
e = 0.01
r["sis_th_1m"] = f"≈ {es(math.degrees(e * 1.0 / RB.via), 1)}°"
r["sis_y_1m"] = f"≈ {es(e * 1.0 ** 2 / (2 * RB.via) * 100, 1)} cm"
r["sis_y_4m"] = f"≈ {es(e * 4.0 ** 2 / (2 * RB.via) * 100, 0)} cm"
orden, total = ordenes_cuadrado(1.0, 0.2, 1.0)
d0 = simular(orden, total)
r["cuad_cero"] = f"{es(math.hypot(d0['xo'][-1], d0['yo'][-1]) * 1e3, 2)} mm"
d1 = simular(orden, total, errores=Errores(radio_d=1.01))
r["cuad_radio_real"] = f"≈ {es(math.hypot(d1['x'][-1], d1['y'][-1]) * 100, 0)} cm"
r["cuad_radio_odo"] = f"{es(math.hypot(d1['xo'][-1], d1['yo'][-1]) * 1e3, 2)} mm"
d2 = simular(orden, total, errores=Errores(via=1.02))
r["cuad_via_real"] = f"≈ {es(math.hypot(d2['x'][-1], d2['y'][-1]) * 100, 0)} cm"
r["cuad_via_th"] = f"≈ {es(math.degrees(d2['th'][-1] - 2 * math.pi), 1)}°"

# --- Errores aleatorios ----------------------------------------------------------------
k, L = 0.002, 4.0
s = sigmas_teoricas(L, k, RB.via)
mc = montecarlo_recta(L, 2000, k)
r["ale_th"] = f"≈ {es(math.degrees(s['th']), 1)}°"
r["ale_y"] = f"≈ {es(s['y'] * 100, 1)} cm"
r["ale_th_mc"] = f"≈ {es(math.degrees(np.std(mc['eth'])), 1)}°"
r["ale_y_mc"] = f"≈ {es(np.std(mc['ey']) * 100, 1)} cm"
s1 = sigmas_teoricas(1.0, k, RB.via)
r["ale_y_1m"] = f"≈ {es(s1['y'] * 100, 2)} cm"
r["ale_x_05"] = f"≈ {es(sigmas_teoricas(0.5, k, RB.via)['x'] * 1e3, 1)} mm"

# --- Pure pursuit -----------------------------------------------------------------------
kap, _, _ = curvatura((0, 0, 0), (math.sqrt(0.25 ** 2 - 0.1 ** 2), 0.1))
r["pp_kappa"] = f"{es(kap, 1)} m⁻¹"
r["pp_radio"] = f"≈ {es(1 / kap, 3)} m"
r["pp_w"] = f"{es(0.2 * kap, 2)} rad/s"
camino = [(0.0, 0.0), (3.0, 0.0)]
dp = simular(PurePursuit(camino), 30.0, pose0=(0.0, 0.3, 0.0), tau_rueda=0.03)
err = np.array([error_lateral(camino, x, y) for x, y in zip(dp["x"], dp["y"])])
i1 = np.argmax(err < 0.01)
r["pp_x_1cm"] = f"≈ {es(dp['x'][i1], 2)} m"
r["pp_t_1cm"] = f"≈ {es(dp['t'][i1], 1)} s"
r["pp_t_fin"] = f"≈ {es(dp['t'][-1], 1)} s"
pts = [(0, 0), (1, 0), (1, 1), (0, 1), (0, 0)]
dq = simular(PurePursuit(pts), 60.0, pose0=(0.0, -0.1, 0.3), tau_rueda=0.03)
r["pp_esquina"] = f"≈ {es(max(error_lateral(pts, x, y) for x, y in zip(dq['x'][400:], dq['y'][400:])) * 100, 1)} cm"
r["pp_cuad_t"] = f"≈ {es(dq['t'][-1], 1)} s"
# Recorte teórico de una esquina de 90° (arco tangente a los dos lados con radio L·√2/2... aprox.)

# --- Seguidor de línea ---------------------------------------------------------------------
reg = Regleta()
v = 0.3
kpc = kp_critico(v, reg.adelanto)
wn, zeta = amortiguamiento(kpc, v, reg.adelanto)
r["seg_kp_crit"] = f"≈ {es(kpc, 0)} (m·s)⁻¹"
r["seg_wn"] = f"{es(wn, 0)} rad/s"
r["seg_rango"] = f"±{es((reg.n - 1) / 2 * reg.separacion * 1e3, 0)} mm"
r["seg_ess_p"] = f"≈ {es(v / (0.5 * kpc) * 1e3, 1)} mm"
dsp = simular_seguidor(ControlLinea(kpc), v, 6.0, LineaCircular(0.5), pose0=(0, 0, 0))
r["seg_ess_p_sim"] = f"≈ {es(dsp['e_real'][-300:].mean() * 1e3, 1)} mm"
for kk, nombre in ((kpc / 4, "cuarto"), (kpc * 4, "cuadruple")):
    r[f"seg_zeta_{nombre}"] = f"{es(amortiguamiento(kk, v, reg.adelanto)[1], 2)}"
ds = simular_seguidor(ControlLinea(kpc), v, 3.0)
r["seg_sobre"] = f"{es(max(0, ds['e_real'].max()) * 1e3, 2)} mm"
r["seg_vueltas_lazo"] = f"{es(0.002 * v * 1e3, 1)} mm"

# --- Frenada ante obstáculos ----------------------------------------------------------------
vo, a, t_lat = 0.30, 1.0, 0.06 + 0.033 + 0.005
r["fr_lat"] = f"≈ {es(t_lat * 1e3, 0)} ms"
r["fr_d_lat"] = f"≈ {es(vo * t_lat * 100, 1)} cm"
r["fr_d_freno"] = f"≈ {es(vo ** 2 / (2 * a) * 100, 1)} cm"
r["fr_total"] = f"≈ {es((vo * t_lat + vo ** 2 / (2 * a)) * 100, 1)} cm"
c_son = 343.2
r["us_2m"] = f"≈ {es(2 * 2 / c_son * 1e3, 1)} ms"
r["us_15cm"] = f"≈ {es(2 * 0.15 / c_son * 1e3, 2)} ms"

# --- Dos núcleos ----------------------------------------------------------------------------
r["telem_bytes"] = "≈ 45"
r["telem_uso"] = f"≈ {es(45 * 10 * 10 / 115200 * 100, 0)} %"
# --- Ejercicios -------------------------------------------------------------------------------
from robot.diferencial import avanzar_pose, limitar_ruedas  # noqa: E402
from robot.seguidor import amortiguamiento as amort  # noqa: E402

r["e1_wi"] = f"{es((0.3 - 2 * 0.18 / 2) / 0.04, 1)} rad/s"
r["e1_wd"] = f"{es((0.3 + 2 * 0.18 / 2) / 0.04, 1)} rad/s"
r["e1_R"] = f"{es(0.3 / 2, 2)} m"
r["e1_wsitio"] = f"≈ {es(2 * 0.04 * 10 / 0.18, 2)} rad/s"
k2 = 2 * math.pi * 0.0325 / 1320
r["e2_mm"] = f"≈ {es(k2 * 1e3, 3)} mm"
r["e2_ds"] = f"≈ {es((40 + 52) / 2 * k2 * 1e3, 2)} mm"
r["e2_dth"] = f"≈ {es(math.degrees(12 * k2 / 0.15), 2)}°"
pe, pm, pa = (avanzar_pose(0, 0, 0, 0.01, 0.2, m) for m in ("euler", "medio", "arco"))
for nom, p in (("eu", pe), ("me", pm), ("ar", pa)):
    r[f"e3_{nom}_x"] = f"{es(p[0] * 1e3, 4)} mm"
    r[f"e3_{nom}_y"] = f"{es(p[1] * 1e3, 4)} mm"
r["e3_eu_ar"] = f"≈ {es(math.hypot(pe[0] - pa[0], pe[1] - pa[1]) * 1e6, 0)} µm"
r["e3_me_ar"] = f"≈ {es(math.hypot(pm[0] - pa[0], pm[1] - pa[1]) * 1e6, 1)} µm"
wi4, wd4 = ruedas_desde_cuerpo(0.6, 3.0)
v4, w4 = limitar_ruedas(0.6, 3.0)
r["e4_wi"] = f"≈ {es(wi4, 1)} rad/s"
r["e4_wd"] = f"≈ {es(wd4, 1)} rad/s"
r["e4_f"] = f"≈ {es(RB.w_rueda_max / wd4, 3)}"
r["e4_v"] = f"≈ {es(v4, 3)} m/s"
r["e4_w"] = f"≈ {es(w4, 2)} rad/s"
r["e4_wi_sat"] = f"≈ {es(wi4 * RB.w_rueda_max / wd4, 2)} rad/s"
r["e4_w_mal"] = f"≈ {es(RB.radio * (RB.w_rueda_max - wi4) / RB.via, 2)} rad/s"
r["e5_th"] = f"≈ {es(math.degrees(0.005 * 2 / 0.15), 2)}°"
r["e5_y"] = f"≈ {es(0.005 * 4 / (2 * 0.15) * 100, 1)} cm"
for L in (1, 9):
    s7 = sigmas_teoricas(L, 0.003, 0.15)
    r[f"e7_th_{L}"] = f"≈ {es(math.degrees(s7['th']), 2)}°"
    r[f"e7_y_{L}"] = f"≈ {es(s7['y'] * 100, 1)} cm"
kc8 = kp_critico(0.4, 0.05)
r["e8_kp"] = f"{es(kc8, 0)} (m·s)⁻¹"
r["e8_wn"] = f"{es(amort(kc8, 0.4, 0.05)[0], 0)} rad/s"
r["e8_zeta"] = f"≈ {es(amort(kc8, 0.8, 0.05)[1], 2)}"
r["e8_wn2"] = f"≈ {es(amort(kc8, 0.8, 0.05)[0], 1)} rad/s"
for L in (0.1, 0.25, 0.5):
    d9 = simular(PurePursuit(pts, anticipacion=L), 80.0, pose0=(0.0, 0.0, 0.0), tau_rueda=0.03)
    nombre = str(L).replace(".", "")
    r[f"e9_rec_{nombre}"] = f"≈ {es(max(error_lateral(pts, x, y) for x, y in zip(d9['x'], d9['y'])) * 100, 1)} cm"
k10 = 2 * (-0.12) / 0.3 ** 2
wi10, wd10 = ruedas_desde_cuerpo(0.25, 0.25 * k10)
r["e10_k"] = f"≈ {es(k10, 2)} m⁻¹"
r["e10_R"] = f"≈ {es(1 / abs(k10), 3)} m"
r["e10_w"] = f"≈ {es(0.25 * k10, 3)} rad/s"
r["e10_wi"] = f"≈ {es(wi10, 2)} rad/s"
r["e10_wd"] = f"≈ {es(wd10, 2)} rad/s"
for a, nom in ((1.5, "seco"), (0.75, "mojado")):
    r[f"e11_freno_{nom}"] = f"≈ {es(0.5 ** 2 / (2 * a) * 100, 1)} cm"
    r[f"e11_total_{nom}"] = f"≈ {es((0.5 * 0.08 + 0.5 ** 2 / (2 * a)) * 100, 1)} cm"
r["e11_lat"] = f"{es(0.5 * 0.08 * 100, 0)} cm"
s12 = sigmas_teoricas(10, 0.002, 0.15)
r["e12_ale"] = f"≈ {es(s12['y'] * 100, 0)} cm"
r["e12_sis"] = f"≈ {es(0.001 * 10 ** 2 / (2 * 0.15) * 100, 0)} cm"
t12 = 10 / 0.25
r["e12_t"] = f"{es(t12, 0)} s"
r["e12_th_fin"] = f"≈ {es(0.5 * t12 / 60, 2)}°"
r["e12_giro"] = f"≈ {es(0.25 * math.radians(0.5) / 60 * t12 ** 2 / 2 * 100, 1)} cm"
r["e12_x"] = f"≈ {es(s12['x'] * 1e3, 1)} mm"
r["e13_cm"] = f"{es(0.2 * 0.5 * 100, 0)} cm"
print(json.dumps(r, ensure_ascii=False, indent=1))
