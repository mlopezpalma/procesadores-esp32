"""Capítulo 75 — números calculados del robot autónomo de dos núcleos.

Hipótesis (las del texto):
- Robot ROBOT_EJEMPLO del capítulo 29 (ruedas de 65 mm, vía de 150 mm), a 0,25 m/s.
- Tareas y consumos de python/robot/presupuesto.py (TAREAS_75A, CONSUMO_75A): los tiempos de
  cálculo y algunos consumos son supuestos hasta medirlos.
- Batería de 3 celdas de litio, 11,1 V y 2200 mAh (supuesto), 80 % aprovechable; regulador
  conmutado de 5 V con rendimiento del 85 % (supuesto).
- Cámara: franja de 0,20 m de ancho a 0,15 m del eje, 160 × 120 píxeles, 25 fotogramas/s.
- Deceleración máxima 1 m/s² (la hipótesis del capítulo 29).
Imprime un único JSON {clave: texto ya formateado}.
"""
import json
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "python"))

import numpy as np  # noqa: E402

from robot import autonomo as A  # noqa: E402
from robot import comportamiento as C  # noqa: E402
from robot import presupuesto as P  # noqa: E402
from robot.seguidor import amortiguamiento  # noqa: E402


def es(x, dec=1):
    return f"{x:.{dec}f}".replace(".", ",").replace("-", "−")


r = {}
V = 0.25
# --- CPU ----------------------------------------------------------------------------------
for t in P.TAREAS_75A:
    r[f"u_{t.nombre}"] = f"{es(100 * t.c_ms / t.periodo_ms, 1)} %"
for n in (0, 1):
    tareas = [t for t in P.TAREAS_75A if t.nucleo == n]
    u = P.utilizacion(P.TAREAS_75A, n)
    r[f"u_nucleo{n}"] = f"{es(100 * u, 1)} %"
    r[f"libre_nucleo{n}"] = f"{es(100 * (1 - u), 1)} %"
    r[f"ll_nucleo{n}"] = f"{es(100 * P.cota_liu_layland(len(tareas)), 1)} %"
    r[f"n_nucleo{n}"] = str(len(tareas))
    for nombre, rt in P.tiempo_respuesta(P.TAREAS_75A, n).items():
        r[f"r_{nombre}"] = f"{es(rt, 1)} ms"
u_todo = P.utilizacion(P.TAREAS_75A, 0) + P.utilizacion(P.TAREAS_75A, 1)
r["u_un_nucleo"] = f"{es(100 * u_todo, 1)} %"
un = [P.Tarea(t.nombre, 0, t.periodo_ms, t.c_ms, t.prioridad) for t in P.TAREAS_75A]
r["ll_seis"] = f"{es(100 * P.cota_liu_layland(6), 1)} %"
rt_un = P.tiempo_respuesta(un, 0)
r["r_vision_un_nucleo"] = f"{es(rt_un['vision'], 1)} ms"
r["r_telemetria_un_nucleo"] = f"{es(rt_un['telemetria'], 1)} ms"
r["ll_inf"] = f"≈ {es(100 * math.log(2), 1)} %"

# --- Bus I2C ------------------------------------------------------------------------------
bits_mpu = (2 + 1 + 14) * 9 + 3   # dirección y registro, dirección de lectura, 14 datos; arranques y parada
r["i2c_mpu_us"] = f"≈ {es(bits_mpu / 400e3 * 1e6, 0)} µs"
r["i2c_mpu_frac"] = f"≈ {es(100 * bits_mpu / 400e3 / 0.005, 0)} %"

# --- UART del radar -----------------------------------------------------------------------
r["radar_trama_ms"] = f"≈ {es(30 * 10 / 256000 * 1e3, 2)} ms"
r["radar_bytes_s"] = f"{30 * 10} B/s"
r["radar_bytes_33"] = f"≈ {es(300 * 0.033, 0)} B"

# --- Cámara y seguidor --------------------------------------------------------------------
cam = A.Camara()
r["px_mm"] = f"≈ {es(cam.ancho / 160 * 1e3, 2)} mm"
r["avance_fotograma"] = f"{es(V * cam.periodo * 100, 0)} cm"
r["fotograma_bytes"] = f"{160 * 120} B"
r["fotograma_dos"] = f"{es(2 * 160 * 120 / 1024, 1)} KiB"
par = C.Parametros()
kp_eq = par.kp / (cam.ancho / 2)          # rad/s por metro de desplazamiento lateral
r["kp_eq"] = f"{es(kp_eq, 0)} rad/(s·m)"
wn, z = amortiguamiento(kp_eq, V, cam.adelanto)
r["seg_wn"] = f"≈ {es(wn, 2)} rad/s"
r["seg_zeta"] = f"≈ {es(z, 2)}"
r["seg_periodo"] = f"≈ {es(2 * math.pi / wn, 1)} s"
r["retraso_total_ms"] = f"{es((cam.retraso + 0.020 + 0.005) * 1e3, 0)} ms"
fase = math.degrees(wn * (cam.retraso + 0.020 + 0.005))
r["retraso_fase"] = f"≈ {es(fase, 1)}°"

# --- Frenada ------------------------------------------------------------------------------
a = 1.0
t_lat = 0.033 + 0.033 + 0.020 + 0.005     # medida del láser, tarea de sensores, comportamiento, control
r["fr_lat"] = f"{es(t_lat * 1e3, 0)} ms"
r["fr_d_lat"] = f"≈ {es(V * t_lat * 100, 1)} cm"
r["fr_d_freno"] = f"≈ {es(V ** 2 / (2 * a) * 100, 1)} cm"
r["fr_total"] = f"≈ {es((V * t_lat + V ** 2 / (2 * a)) * 100, 1)} cm"
v_llegada = par.f_min * par.v_crucero
r["v_llegada"] = f"{es(v_llegada * 100, 0)} cm/s"
r["fr_total_llegada"] = f"≈ {es((v_llegada * t_lat + v_llegada ** 2 / (2 * a)) * 100, 1)} cm"
tau = (par.d_lento - par.d_parada) / par.v_crucero   # sin f_min: d(t) − d_parada ∝ e^(−t/τ)
r["tau_aprox"] = f"{es(tau, 1)} s"
r["aprox_99"] = f"≈ {es(tau * math.log(100), 1)} s"

# --- Simulación ---------------------------------------------------------------------------
esc = A.Escenario()
d = A.simular(esc, 30.0)
lat = A.error_lateral(esc, d)
r["sim_lat_max"] = f"≈ {es(lat[200:].max() * 1e3, 1)} mm"
r["sim_lat_media"] = f"≈ {es(lat[200:].mean() * 1e3, 1)} mm"
r["sim_vuelta_s"] = f"≈ {es(esc.pista.longitud() / np.mean(np.abs(d['v'][200:])), 1)} s"
r["pista_m"] = f"≈ {es(esc.pista.longitud(), 2)} m"
eo = A.Escenario(obstaculos=[A.Obstaculo(1.2, 0.0, 0.05, hasta=10.0)])
do = A.simular(eo, 16.0)
hol = np.hypot(do["x"] - 1.2, do["y"]) - 0.05 - eo.radio_robot
r["sim_holgura"] = f"≈ {es(hol[do['t'] < 10].min() * 100, 1)} cm"
k = np.where(do["estado"] == C.OBSTACULO)[0]
r["sim_t_obst"] = f"{es(do['t'][k[0]], 2)} s"
k2 = np.where((do["estado"] == C.SIGUE_LINEA) & (do["t"] > 10))[0]
r["sim_t_sigue"] = f"{es(do['t'][k2[0]], 2)} s"
ep = A.Escenario(personas=[A.Persona(1.5, -1.0, 0.0, 0.5)])
dp = A.simular(ep, 14.0)
kp_ = np.where(dp["estado"] == C.PERSONA)[0]
r["sim_persona_s"] = f"≈ {es(dp['t'][kp_[-1]] - dp['t'][kp_[0]], 1)} s"

# --- Potencia -----------------------------------------------------------------------------
VB, CAP = 11.1, 2.2
pm = P.potencia_media(P.CONSUMO_75A, VB)
r["p_motores"] = f"≈ {es(pm['bateria'], 2)} W"
r["p_5v"] = f"≈ {es(pm['5V'], 2)} W"
r["p_5v_bat"] = f"≈ {es(pm['5V'] / 0.85, 2)} W"
r["p_total"] = f"≈ {es(pm['total'], 1)} W"
r["i_total"] = f"≈ {es(pm['corriente'] * 1e3, 0)} mA"
r["autonomia_h"] = f"≈ {es(P.autonomia_h(CAP, VB, pm['total']), 1)} h"
quieto = [c for c in P.CONSUMO_75A if not c.nombre.startswith("motores")]
pq = P.potencia_media(quieto, VB)
r["p_quieto"] = f"≈ {es(pq['total'], 1)} W"
r["autonomia_quieto_h"] = f"≈ {es(P.autonomia_h(CAP, VB, pq['total']), 1)} h"
r["frac_radar"] = f"≈ {es(100 * 0.120 * 5 / 0.85 / pm['total'], 0)} %"
r["frac_motores"] = f"≈ {es(100 * pm['bateria'] / pm['total'], 0)} %"
i_5 = pm["5V"] / 5.0
r["i_5v"] = f"≈ {es(i_5 * 1e3, 0)} mA"
for c in P.CONSUMO_75A:
    clave = {"motores (dos, en marcha)": "c_motores", "HLK-LD2450": "c_radar",
             "VL53L0X midiendo": "c_tof", "MPU-6050": "c_imu"}.get(c.nombre)
    if clave:
        r[clave] = f"{es(c.corriente_a * 1e3, 1 if c.corriente_a < 0.01 else 0)} mA"
r["autonomia_sin_radar_h"] = f"≈ {es(P.autonomia_h(CAP, VB, pm['total'] - 0.12 * 5 / 0.85), 1)} h"

# --- INA219 -------------------------------------------------------------------------------
I = pm["corriente"]
r["ina_lsb_i"] = f"{es(10e-6 / 0.1 * 1e3, 1)} mA"
r["ina_caida"] = f"≈ {es(I * 0.1 * 1e3, 0)} mV"
r["ina_pot"] = f"≈ {es(I ** 2 * 0.1 * 1e3, 0)} mW"
r["v_corte_celda"] = f"{es(par.v_bateria_min / 3, 1)} V"

# --- Telemetría ---------------------------------------------------------------------------
ejemplo = ('{"t":123456,"estado":"sigue_linea","motivo":0,"x":1.234,"y":0.012,"th":0.123,'
           '"v":0.250,"w":0.100,"w_imu":0.098,"e":0.05,"d_obst":1.500,"d_persona":-1.00,'
           '"bat_v":11.10,"bat_a":0.512,"incl":2.0,"us":[350,9000,150,1200]}')
r["json_bytes"] = f"≈ {len(ejemplo)} B"
r["json_bps"] = f"≈ {es(len(ejemplo) * 8 * 2 / 1000, 1)} kbit/s"
r["ble_bps"] = f"{8 * 8 * 10} bit/s"

# --- Varios -----------------------------------------------------------------------------------
r["pullup_tres"] = f"≈ {es(1 / (3 / 10e3) / 1e3, 1)} kΩ"
r["mando_v_max"] = f"±{es(127 * 0.01, 2)} m/s"
r["mando_w_max"] = f"±{es(127 * 0.05, 2)} rad/s"
r["ina_i_max"] = f"{es(0.320 / 0.1, 1)} A"
r["tau_incl"] = f"≈ {es(0.005 / 0.05, 1)} s"
dc = A.simular(A.Escenario(obstaculos=[A.Obstaculo(1.2, 0.0, 0.05, hasta=10.0)],
                           personas=[A.Persona(0.6, 2.2, 0.0, -0.5, t0=20.0, t1=27.0)]), 32.0)
kc = np.where(dc["estado"] == C.PERSONA)[0]
r["fig_persona_s"] = f"≈ {es(dc['t'][kc[-1]] - dc['t'][kc[0]], 0)} s"

# --- Soluciones de los ejercicios -------------------------------------------------------------
import struct  # noqa: E402
wn4, z4 = amortiguamiento(kp_eq, 0.4, cam.adelanto)
r["e1_wn"] = f"≈ {es(wn4, 2)} rad/s"
r["e1_zeta"] = f"≈ {es(z4, 2)}"
r["e1_fase"] = f"≈ {es(math.degrees(wn4 * 0.065), 1)}°"
kp_08 = 0.4 * (2 * 0.8 / cam.adelanto) ** 2
r["e1_kpeq_08"] = f"≈ {es(kp_08, 1)} rad/(s·m)"
r["e1_kp_08"] = f"≈ {es(kp_08 * cam.ancho / 2, 2)}"
wn08 = math.sqrt(kp_08 * 0.4)
r["e1_wn_08"] = f"≈ {es(wn08, 2)} rad/s"
r["e1_fase_08"] = f"≈ {es(math.degrees(wn08 * 0.065), 1)}°"
d_08 = 2 * 0.8 / math.sqrt(kp_eq / 0.4)
r["e1_d_08"] = f"≈ {es(d_08 * 100, 1)} cm"
t3 = [P.Tarea("radio", 0, 10, 1, 3), P.Tarea("comp", 0, 20, 0.2, 2), P.Tarea("sens", 0, 33, 1.5, 1)]
r["e2_u"] = f"≈ {es(100 * P.utilizacion(t3, 0), 1)} %"
r["e2_ll"] = f"≈ {es(100 * P.cota_liu_layland(3), 1)} %"
r["e2_r"] = f"{es(P.tiempo_respuesta(t3, 0)['sens'], 1)} ms"
inv = [P.Tarea("control", 1, 5, 0.6, 1), P.Tarea("vision", 1, 40, 12, 2)]
rc = 0.6
while True:
    n_ = 0.6 + math.ceil(rc / 40) * 12
    if n_ == rc:
        break
    rc = n_
r["e3_r"] = f"{es(rc, 1)} ms"
r["e3_perdidos"] = f"{math.ceil(rc / 5) - 1}"
for nom, tl in (("33", t_lat), ("20", t_lat - 0.013)):
    r[f"e4_d_{nom}"] = f"≈ {es((0.4 * tl + 0.4 ** 2 / 2) * 100, 1)} cm"
r["e4_lat20"] = f"{es((t_lat - 0.013) * 1e3, 0)} ms"
for nom, eta in (("85", 0.85), ("70", 0.70)):
    pt = P.potencia_media(P.CONSUMO_75A, VB, rendimiento=eta)["total"]
    r[f"e5_p_{nom}"] = f"≈ {es(pt, 2)} W"
    r[f"e5_h_{nom}"] = f"≈ {es(P.autonomia_h(3.0, VB, pt), 2)} h"
p_marcha_sr = pm["total"] - 0.12 * 5 / 0.85
p_espera_sr = pq["total"] - 0.12 * 5 / 0.85
r["e7_h_marcha"] = f"≈ {es(P.autonomia_h(CAP, VB, p_marcha_sr), 2)} h"
r["e7_h_base"] = f"≈ {es(P.autonomia_h(CAP, VB, pm['total']), 2)} h"
r["e7_p_espera"] = f"≈ {es(p_espera_sr, 2)} W"
r["e7_p_media"] = f"≈ {es((pm['total'] + p_espera_sr) / 2, 2)} W"
r["e7_h_media"] = f"≈ {es(P.autonomia_h(CAP, VB, (pm['total'] + p_espera_sr) / 2), 2)} h"
r["e7_h_media_con"] = f"≈ {es(P.autonomia_h(CAP, VB, (pm['total'] + pq['total']) / 2), 2)} h"
for t in un:
    r[f"e10_r_{t.nombre}"] = f"{es(rt_un[t.nombre], 1)} ms"
fmt = "<IBBhhhhhhbHHHhb4H"
r["e11_bytes"] = f"{struct.calcsize(fmt)} B"
r["e11_bps"] = f"{struct.calcsize(fmt) * 8 * 2} bit/s"
r["e11_ahorro"] = f"≈ {es(len(ejemplo) / struct.calcsize(fmt), 1)}"
r["e12_parada"] = r["fr_total"]
r["e5_min"] = f"≈ {es((P.autonomia_h(3.0, VB, P.potencia_media(P.CONSUMO_75A, VB)['total']) - P.autonomia_h(3.0, VB, P.potencia_media(P.CONSUMO_75A, VB, rendimiento=0.70)['total'])) * 60, 0)} min"
r["e7_p_radar"] = f"≈ {es(0.12 * 5 / 0.85, 2)} W"
r["e4_frenada"] = f"{es(0.4 ** 2 / 2 * 100, 0)} cm"
r["e10_control_rr"] = f"{es(0.6 + 1.0, 1)} ms"

print(json.dumps(r, ensure_ascii=False))
