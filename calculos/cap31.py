"""Capítulo 31 — números calculados: brazo de 3 grados de libertad.

Hipótesis (las mismas que el texto): BRAZO_EJEMPLO de repo/python/robot/brazo.py
(d1 = 70 mm, a2 = 100 mm, a3 = 120 mm; base ±90°, hombro 0…180°, codo −150…0°);
servos con pulsos de 500 a 2400 µs para 0…180°; masas supuestas: brazo 20 g, antebrazo
30 g, servo del codo 55 g y carga 50 g. PCA9685: 12 bits y oscilador de 25 MHz (hoja de
datos de NXP). ESP32Servo: temporizador de 10 bits por defecto (ESP32Servo.h, 3.2.1).
Imprime un único JSON {clave: texto ya formateado}.
"""
import json
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "python"))

import numpy as np  # noqa: E402

from robot.brazo import (BRAZO_EJEMPLO as B, directa, espacio_de_trabajo, inversa, jacobiano,  # noqa: E402
                         par_gravedad_hombro, pulsos, quintica, tray_articular, velocidad_maxima_quintica)


def es(x, dec=1):
    return f"{x:.{dec}f}".replace(".", ",").replace("-", "−")


def grados(q):
    return math.degrees(q)


r = {}
r["alcance_max"] = f"{es((B.a2 + B.a3) * 1e3, 0)} mm"
r["alcance_min"] = f"{es(abs(B.a3 - B.a2) * 1e3, 0)} mm"
# Ejemplo de inversa: p = (150, 50, 60) mm
p = (0.150, 0.050, 0.060)
rho = math.hypot(p[0], p[1])
s = p[2] - B.d1
c3 = (rho ** 2 + s ** 2 - B.a2 ** 2 - B.a3 ** 2) / (2 * B.a2 * B.a3)
q = inversa(p)
r["ej_rho"] = f"≈ {es(rho * 1e3, 1)} mm"
r["ej_s"] = f"{es(s * 1e3, 0)} mm"
r["ej_dist"] = f"≈ {es(math.hypot(rho, s) * 1e3, 1)} mm"
r["ej_c3"] = f"≈ {es(c3, 4)}"
r["ej_q1"] = f"≈ {es(grados(q[0]), 2)}°"
r["ej_q2"] = f"≈ {es(grados(q[1]), 2)}°"
r["ej_q3"] = f"≈ {es(grados(q[2]), 2)}°"
r["ej_beta"] = f"≈ {es(grados(math.atan2(s, rho)), 2)}°"
r["ej_gamma"] = f"≈ {es(grados(math.atan2(B.a3 * math.sin(q[2]), B.a2 + B.a3 * math.cos(q[2]))), 2)}°"
qa = inversa(p, codo_arriba=False, comprobar_limites=False)
r["ej_q2_abajo"] = f"≈ {es(grados(qa[1]), 2)}°"
r["ej_q3_abajo"] = f"≈ {es(grados(qa[2]), 2)}°"
us = pulsos(q)
r["ej_us"] = ", ".join(f"{u:.0f}" for u in us) + " µs"
# Resolución de los servos
paso_pca = 1 / 50 / 4096
r["pca_paso"] = f"≈ {es(paso_pca * 1e6, 2)} µs"
gpu = 180 / (2400 - 500)
r["pca_grados"] = f"≈ {es(paso_pca * 1e6 * gpu, 2)}°"
r["pca_prescale"] = str(round(25e6 / (4096 * 50)) - 1)
r["pca_f_real"] = f"≈ {es(25e6 / (4096 * (round(25e6 / (4096 * 50)) - 1 + 1)), 2)} Hz"
paso10 = 1 / 50 / 1024
paso14 = 1 / 50 / 16384
r["ledc10_paso"] = f"≈ {es(paso10 * 1e6, 1)} µs"
r["ledc10_grados"] = f"≈ {es(paso10 * 1e6 * gpu, 2)}°"
r["ledc14_paso"] = f"≈ {es(paso14 * 1e6, 2)} µs"
r["ledc14_grados"] = f"≈ {es(paso14 * 1e6 * gpu, 2)}°"
r["punta_mm_pca"] = f"≈ {es((B.a2 + B.a3) * math.radians(paso_pca * 1e6 * gpu) * 1e3, 1)} mm"
r["punta_mm_10"] = f"≈ {es((B.a2 + B.a3) * math.radians(paso10 * 1e6 * gpu) * 1e3, 1)} mm"
# Jacobiano y singularidad
J = jacobiano(q)
r["det_J"] = f"≈ {es(np.linalg.det(J) * 1e3, 2)}·10⁻³ m³"
qs = (0.0, math.radians(30), math.radians(-5))
r["det_J_casi"] = f"≈ {es(np.linalg.det(jacobiano(qs)) * 1e3, 2)}·10⁻³ m³"
# Cerca de estirado: cuánto hay que girar el codo para acercar 1 mm la punta radialmente
for ang in (60, 10, 2):
    q3 = -math.radians(ang)
    dist = math.sqrt(B.a2 ** 2 + B.a3 ** 2 + 2 * B.a2 * B.a3 * math.cos(q3))
    ddist_dq3 = B.a2 * B.a3 * math.sin(-q3) / dist
    r[f"sens_{ang}"] = f"≈ {es(math.degrees(1e-3 / ddist_dq3), 2)}°"
# Par de gravedad en el hombro
q_hor = (0.0, 0.0, 0.0)
r["par_hombro_hor"] = f"≈ {es(par_gravedad_hombro(q_hor), 3)} N·m"
r["par_hombro_hor_kgcm"] = f"≈ {es(par_gravedad_hombro(q_hor) / 9.81 * 100, 1)} kgf·cm"
r["par_hombro_ej"] = f"≈ {es(par_gravedad_hombro(q), 3)} N·m"
r["par_hombro_sin_carga"] = f"≈ {es(par_gravedad_hombro(q_hor, m_carga=0.0), 3)} N·m"
# Trayectorias
r["quint_pico"] = "15/8"
r["quint_acel"] = f"≈ {es(10 / math.sqrt(3), 2)}"
r["ej_vpico_90_05"] = f"≈ {es(velocidad_maxima_quintica(90, 0.5), 0)}°/s"
r["ej_apico_90_05"] = f"≈ {es(10 / math.sqrt(3) * 90 / 0.5 ** 2, 0)}°/s²"
p0, p1 = (0.12, -0.08, 0.05), (0.12, 0.08, 0.05)
t = tray_articular(inversa(p0), inversa(p1), 1.0, 0.01)
pts = np.array([directa(qi) for qi in t])
a, bb = np.array(p0), np.array(p1)
u = (bb - a) / np.linalg.norm(bb - a)
desv = np.linalg.norm(np.cross(pts - a, u), axis=1)
r["art_desvio"] = f"≈ {es(desv.max() * 1e3, 1)} mm"
r["art_q1_ini"] = f"≈ {es(grados(inversa(p0)[0]), 1)}°"
# Espacio de trabajo: área alcanzable en el plano del brazo
rho_w, z_w = espacio_de_trabajo(B, 301)
r["ws_z_max"] = f"{es((B.d1 + B.a2 + B.a3) * 1e3, 0)} mm"
r["ciclos_trayectoria"] = str(int(1.0 / 0.02))
# --- Ejercicios -------------------------------------------------------------------------------
from robot.brazo import Brazo, Inalcanzable  # noqa: E402

d2r = math.radians
x1 = 80 * math.cos(d2r(30)) + 60 * math.cos(d2r(-15))
y1 = 80 * math.sin(d2r(30)) + 60 * math.sin(d2r(-15))
r["e1_x"] = f"≈ {es(x1, 1)} mm"
r["e1_y"] = f"≈ {es(y1, 1)} mm"
q2e = (d2r(30), d2r(60), d2r(-90))
rho2 = 100 * math.cos(d2r(60)) + 120 * math.cos(d2r(-30))
r["e2_rho"] = f"≈ {es(rho2, 1)} mm"
x2, y2, z2 = directa(q2e)
r["e2_x"] = f"≈ {es(x2 * 1e3, 1)} mm"
r["e2_y"] = f"≈ {es(y2 * 1e3, 1)} mm"
r["e2_z"] = f"≈ {es(z2 * 1e3, 1)} mm"
p3 = (0.100, 0.0, 0.150)
rho3, s3 = 0.100, 0.150 - B.d1
c33 = (rho3 ** 2 + s3 ** 2 - B.a2 ** 2 - B.a3 ** 2) / (2 * B.a2 * B.a3)
q3s = inversa(p3)
r["e3_D"] = f"≈ {es(math.hypot(rho3, s3) * 1e3, 1)} mm"
r["e3_c3"] = f"≈ {es(c33, 4)}"
r["e3_q3"] = f"≈ {es(grados(q3s[2]), 2)}°"
r["e3_beta"] = f"≈ {es(grados(math.atan2(s3, rho3)), 2)}°"
r["e3_gamma"] = f"≈ {es(grados(math.atan2(B.a3 * math.sin(q3s[2]), B.a2 + B.a3 * math.cos(q3s[2]))), 2)}°"
r["e3_q2"] = f"≈ {es(grados(q3s[1]), 2)}°"
r["e3_q1"] = f"{es(grados(q3s[0]), 0)}°"
q6 = (0.0, d2r(45), d2r(-30))
rho6 = B.a2 * math.cos(q6[1]) + B.a3 * math.cos(q6[1] + q6[2])
det6 = -B.a2 * B.a3 * rho6 * math.sin(q6[2])
q6b = (0.0, d2r(45), d2r(-2))
rho6b = B.a2 * math.cos(q6b[1]) + B.a3 * math.cos(q6b[1] + q6b[2])
det6b = -B.a2 * B.a3 * rho6b * math.sin(q6b[2])
r["e6_rho"] = f"≈ {es(rho6 * 1e3, 1)} mm"
r["e6_det"] = f"≈ {es(det6 * 1e6, 0)} cm³"
r["e6_det_b"] = f"≈ {es(det6b * 1e6, 0)} cm³"
r["e6_ratio"] = f"≈ {es(det6 / det6b, 1)}"
paso7 = 1e6 / 50 / 4096
g7 = paso7 * 180 / (2300 - 600)
r["e7_grados"] = f"≈ {es(g7, 3)}°"
r["e7_punta"] = f"≈ {es(0.2 * math.radians(g7) * 1e3, 2)} mm"
g7b = 1e6 / 50 / 1024 * 180 / (2300 - 600)
r["e7_grados10"] = f"≈ {es(g7b, 2)}°"
r["e7_punta10"] = f"≈ {es(0.2 * math.radians(g7b) * 1e3, 1)} mm"
pre = round(25e6 / (4096 * 50)) - 1
f8 = 26.2e6 / (4096 * (pre + 1))
cuenta = round(1500e-6 * 50 * 4096)
ancho8 = cuenta / (f8 * 4096)
r["e8_f"] = f"≈ {es(f8, 2)} Hz"
r["e8_cuenta"] = str(cuenta)
r["e8_ancho"] = f"≈ {es(ancho8 * 1e6, 0)} µs"
r["e8_grados"] = f"≈ {es((1500 - ancho8 * 1e6) * 180 / 1900, 1)}°"
r["e9_v"] = f"{es(15 / 8 * 120 / 0.8, 0)}°/s"
r["e9_a"] = f"≈ {es(10 / math.sqrt(3) * 120 / 0.8 ** 2, 0)}°/s²"
r["e9_servo"] = f"{es(60 / 0.12, 0)}°/s"
for nom, q10, carga in (("60", (0.0, d2r(60), 0.0), 0.05), ("60sin", (0.0, d2r(60), 0.0), 0.0)):
    t10 = par_gravedad_hombro(q10, m_carga=carga)
    r[f"e10_{nom}"] = f"≈ {es(t10, 3)} N·m"
    r[f"e10_{nom}_kgcm"] = f"≈ {es(t10 / 9.81 * 100, 2)} kgf·cm"
for nom, xx in (("lejos", 0.18), ("cerca", 0.12)):
    pa, pb = (xx, -0.05, 0.04), (xx, 0.05, 0.04)
    tq = tray_articular(inversa(pa), inversa(pb), 1.0, 0.01)
    pts11 = np.array([directa(x) for x in tq])
    aa, bb2 = np.array(pa), np.array(pb)
    uu = (bb2 - aa) / np.linalg.norm(bb2 - aa)
    r[f"e11_{nom}"] = f"≈ {es(np.linalg.norm(np.cross(pts11 - aa, uu), axis=1).max() * 1e3, 1)} mm"
esq = [(0.15 + dx, dy, 0.03) for dx in (-0.03, 0.03) for dy in (-0.03, 0.03)]
qs12 = [inversa(p) for p in esq]
r["e12_q3_min"] = f"≈ {es(min(abs(grados(q[2])) for q in qs12), 0)}°"
r["e12_q3_max"] = f"≈ {es(max(abs(grados(q[2])) for q in qs12), 0)}°"
rmax12 = max(math.hypot(math.hypot(p[0], p[1]), p[2] - B.d1) for p in esq)
r["e12_dist"] = f"≈ {es(rmax12 * 1e3, 0)} mm"
lim = 0.5e-3 / 0.22
r["e12_grados"] = f"≈ {es(math.degrees(lim), 2)}°"
r["e12_us"] = f"≈ {es(math.degrees(lim) * 1900 / 180, 2)} µs"
print(json.dumps(r, ensure_ascii=False, indent=1))
