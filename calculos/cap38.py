"""Capítulo 38 — Tinta electrónica: números calculados.

Fuentes de los datos (no calculados):
- Hoja de datos del GDEY029T94 (Good Display): refresco completo 3 s, rápido 1,5 s y parcial 0,3 s a 25 °C;
  corriente típica en funcionamiento 3,0 mA a 3,0 V; reposo (sleep, conserva la RAM) 20 µA;
  sueño profundo (deep sleep, pierde la RAM) 1 µA típico; un completo tras 5 parciales o rápidos seguidos.
- GxEPD2 1.6.9, GxEPD2_290_GDEY029T94.h: full_refresh_time 1750 ms, partial_refresh_time 400 ms,
  power_on_time 100 ms, power_off_time 150 ms; GxEPD2_EPD.cpp: SPI a 4 MHz por defecto.
- investigacion/variantes.json: corriente de deep sleep de cada chip.
HIPÓTESIS (las mismas del capítulo de memoria y bajo consumo, cap09.py): batería de 1000 mAh con el 80 %
aprovechable, regulador de 5 µA en reposo, arranque y medida de 0,25 s a 30 mA; el ESP32 espera el BUSY
del panel despierto a 30 mA. Física de la tinta (orden de magnitud, SUPUESTOS): fluido con εr = 2 y
η = 1 mPa·s, potencial zeta de 50 mV, cápsula de 40 µm y 15 V entre electrodos.
Imprime un único JSON {clave: texto ya formateado}.
"""
import json
from pathlib import Path

LIBRO = Path(__file__).resolve().parents[2]
VAR = {d["variante"]: d for d in json.loads((LIBRO / "investigacion" / "variantes.json").read_text(encoding="utf-8"))}


def es(x, dec=1):
    return f"{x:,.{dec}f}".replace(",", " ").replace(".", ",").replace("-", "−")


r = {}
# --- Física: electroforesis --------------------------------------------------------
E0 = 8.854e-12
er, eta, zeta, d, V = 2.0, 1e-3, 0.05, 40e-6, 15.0
mu = er * E0 * zeta / eta                         # Smoluchowski
E = V / d
v = mu * E
r["mu"] = "≈ " + es(mu * 1e10, 1) + " · 10⁻¹⁰ m²/(V·s)"
r["campo"] = "≈ " + es(E / 1e5, 2) + " · 10⁵ V/m"
r["vel"] = "≈ " + es(v * 1e3, 2) + " mm/s"
r["t_cruce"] = "≈ " + es(d / v * 1e3, 0) + " ms"
r["t_cruce_10v"] = "≈ " + es(d / (mu * 10 / d) * 1e3, 0) + " ms"
r["t_cruce_frio"] = "≈ " + es(d / (mu / 3 * E) * 1e3, 0) + " ms"

# --- Tiempos y datos del panel -------------------------------------------------------
HD = {"completo": 3.0, "rapido": 1.5, "parcial": 0.3}
GX = {"completo": 1.75, "parcial": 0.40, "on": 0.10, "off": 0.15}
r["hd_completo"] = es(HD["completo"], 0) + " s"
r["hd_rapido"] = es(HD["rapido"], 1) + " s"
r["hd_parcial"] = es(HD["parcial"], 1) + " s"
r["gx_completo"] = es(GX["completo"] * 1000, 0) + " ms"
r["gx_parcial"] = es(GX["parcial"] * 1000, 0) + " ms"
r["gx_on"] = es(GX["on"] * 1000, 0) + " ms"
r["gx_off"] = es(GX["off"] * 1000, 0) + " ms"
r["razon_hd"] = es(HD["completo"] / HD["parcial"], 0)
r["razon_gx"] = "≈ " + es(GX["completo"] / GX["parcial"], 1)
r["i_panel"] = "3,0 mA"
r["p_panel"] = es(3.0 * 3.0, 0) + " mW"
r["e_completo"] = "≈ " + es(3.0 * 3.0 * HD["completo"], 0) + " mJ"
r["e_parcial"] = "≈ " + es(3.0 * 3.0 * HD["parcial"], 1) + " mJ"
bytes_marco = 296 * 128 // 8
r["bytes_marco"] = es(bytes_marco, 0) + " B"
r["t_spi_marco"] = "≈ " + es(bytes_marco * 8 / 4e6 * 1e3, 1) + " ms"
r["pixeles"] = es(296 * 128, 0)

# --- Estación cada 10 min: dos estrategias ------------------------------------------
CAP, UTIL, I_REG, T_ARR, I_ACT = 1000.0, 0.8, 5.0, 0.25, 30.0
PERIODO = 600.0
I_PANEL = 3.0
for k, v_ in (("cap", f"{es(CAP, 0)} mAh"), ("util", f"{es(UTIL * 100, 0)} %"), ("ireg", f"{es(I_REG, 0)} µA"),
              ("tarr", f"{es(T_ARR, 2)} s"), ("iact", f"{es(I_ACT, 0)} mA")):
    r["h_" + k] = v_


def estacion(variante, t_ref, i_sueno_panel_ua):
    i_chip = VAR[variante]["deep_sleep"]["valor"]
    q_act = T_ARR * I_ACT + t_ref * (I_ACT + I_PANEL)       # mA·s
    t_desp = T_ARR + t_ref
    i_dorm = (i_chip + i_sueno_panel_ua + I_REG) / 1000     # mA
    q_dorm = i_dorm * (PERIODO - t_desp)
    i_media = (q_act + q_dorm) / PERIODO
    horas = CAP * UTIL / i_media
    return q_act, q_dorm, i_media, horas, i_dorm * 1000


t_ref_b = (HD["completo"] + 5 * HD["parcial"]) / 6           # 1 completo + 5 parciales
r["tref_b"] = es(t_ref_b, 2) + " s"
for var, sig in (("ESP32-S3", "s3"), ("ESP32-C3", "c3"), ("ESP32", "e32")):
    r[f"ds_{sig}"] = f"{VAR[var]['deep_sleep']['valor']} µA"
    for est, t_ref, i_p in (("a", HD["completo"], 1.0), ("b", t_ref_b, 20.0)):
        qa, qd, im, h, idorm = estacion(var, t_ref, i_p)
        p = f"{est}_{sig}"
        r[f"qact_{p}"] = "≈ " + es(qa, 1) + " mA·s"
        r[f"qdorm_{p}"] = "≈ " + es(qd, 1) + " mA·s"
        r[f"idorm_{p}"] = es(idorm, 0) + " µA"
        r[f"imedia_{p}"] = "≈ " + es(im * 1000, 0) + " µA"
        r[f"dias_{p}"] = "≈ " + es(h / 24, 0) + " días"
        r[f"pdorm_{p}"] = "≈ " + es(qd / (qa + qd) * 100, 0) + " %"
# Ejercicios
qa, qd, im, h, _ = estacion("ESP32-S3", HD["completo"], 1.0)
r["e_cada1_dias"] = "≈ " + es(CAP * UTIL / ((qa + (7 + 1 + 5) / 1000 * (60 - T_ARR - 3)) / 60) / 24, 0) + " días"
t_rapido = (HD["rapido"] + 5 * HD["parcial"]) / 6
r["e_rapido_tref"] = es(t_rapido, 2) + " s"
q_r = T_ARR * I_ACT + t_rapido * (I_ACT + I_PANEL)
r["e_rapido_qact"] = "≈ " + es(q_r, 1) + " mA·s"
# esperar en light sleep (SUPUESTO 1 mA) en lugar de despierto
q_ls = T_ARR * I_ACT + t_ref_b * (1.0 + I_PANEL)
qd_b = (7 + 20 + 5) / 1000 * (PERIODO - T_ARR - t_ref_b)
r["e_ls_qact"] = "≈ " + es(q_ls, 1) + " mA·s"
r["e_ls_dias"] = "≈ " + es(CAP * UTIL / ((q_ls + qd_b) / PERIODO) / 24, 0) + " días"
r["e_ram_2"] = es(2 * bytes_marco, 0) + " B"
r["e_42_bytes"] = es(400 * 300 // 8, 0) + " B"
import math  # noqa: E402
r["e1_v"] = "≈ " + es(d ** 2 / (mu * 0.060), 0) + " V"
r["e1_t80"] = "≈ " + es((80e-6) ** 2 / (mu * V) * 1e3, 0) + " ms"
r["e2_rapido"] = "≈ " + es(3.0 * 3.0 * HD["rapido"], 1) + " mJ"
r["e4_paginas"] = str(math.ceil(400 * 300 / 8 / 4096))
r["e6_t_ciclo"] = "60 s"
r["e7_qact_b"] = r["qact_b_s3"]
# 10. Estrategia B con el S3; solo uno de cada tres ciclos con parcial cambia
# lo bastante para refrescar. Por cada seis ciclos: 1 completo + 5 «parciales»,
# de los que en 2 de cada 3 solo se arranca y se mide.
q10_arr = T_ARR * I_ACT
q10_comp = q10_arr + HD["completo"] * (I_ACT + I_PANEL)
q10_parc = q10_arr + HD["parcial"] * (I_ACT + I_PANEL)
q10_antes = (q10_comp + 5 * q10_parc) / 6
q10_desp = (q10_comp + 5 * (q10_parc + 2 * q10_arr) / 3) / 6
t10_desp = T_ARR + (HD["completo"] + 5 * HD["parcial"] / 3) / 6
_, qd10_antes, im10_antes, _, idorm10 = estacion("ESP32-S3", t_ref_b, 20.0)
qd10_desp = idorm10 / 1000 * (PERIODO - t10_desp)
im10_desp = (q10_desp + qd10_desp) / PERIODO
r["e10_q_arr"] = es(q10_arr, 1) + " mA·s"
r["e10_q_comp"] = es(q10_comp, 1) + " mA·s"
r["e10_q_parc"] = es(q10_parc, 1) + " mA·s"
r["e10_qact_antes"] = "≈ " + es(q10_antes, 0) + " mA·s"
r["e10_qact_desp"] = "≈ " + es(q10_desp, 0) + " mA·s"
r["e10_qdorm"] = "≈ " + es(qd10_antes, 0) + " mA·s"
r["e10_mejora"] = "≈ " + es((im10_antes / im10_desp - 1) * 100, 0) + " %"
# Etiqueta electrónica: 1 refresco completo al día, C3, CR2032 220 mAh al 80 %, sin regulador
q_dia_ref = T_ARR * I_ACT + HD["completo"] * (I_ACT + I_PANEL)          # mA·s por día
q_dia_dorm = (5 + 1.0) / 1000 * 86400                                    # C3 + panel hibernado
r["e12_q_ref"] = "≈ " + es(q_dia_ref, 0) + " mA·s"
r["e12_q_dorm"] = "≈ " + es(q_dia_dorm, 0) + " mA·s"
dias12 = 220 * 0.8 * 3600 / (q_dia_ref + q_dia_dorm)
r["e12_anios"] = "≈ " + es(dias12 / 365, 1) + " años"
r["e12_i_media"] = "≈ " + es((q_dia_ref + q_dia_dorm) / 86400 * 1000, 1) + " µA"
print(json.dumps(r, ensure_ascii=False))
