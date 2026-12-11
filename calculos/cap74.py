"""Capítulo 74 — Domótica Zigbee: números del texto.

Fuentes (no calculadas):
- Corrientes del ESP32-H2 (hoja v1.3, tablas 5-7 y 5-8, como en
  cap47.py): CPU con relojes 17 mA; 802.15.4 RX 25 mA; TX a 20 dBm
  140 mA. Deep sleep: investigacion/variantes.json.
- Capa física y tramas: python/zigbee/radio.py y trama.py
  (IEEE 802.15.4-2006 y Zigbee 05-3474-21), como en el capítulo 47.
- ED aging timeout: enum esp_zb_aging_timeout_t de esp_zigbee_core.h
  (ESP-IDF 5.5.6, esp-zigbee-lib del núcleo 3.3.13).
- AO3400A (Alpha & Omega, rev. 3.1, como cap24.py): RDS(on) < 48 mΩ con
  VGS = 2,5 V; resistencia térmica 125 °C/W.
- Partición NVS de zigbee_zczr.csv del núcleo 3.3.13: 0x5000 (20 KB).
  Entradas de NVS de 32 B y páginas de 4096 B con 126 entradas
  (documentación de NVS de ESP-IDF 5.5).
HIPÓTESIS (las del capítulo 47, salvo las marcadas; todas pendientes
de medir en placa): LiPo de 1000 mAh al 80 %, regulador de 5 µA,
autodescarga del 2 % al mes; arranque 0,3 s a 17 mA; red 1 s a 25 mA
(escenario «rápido» del 47); 10 tramas del tamaño de un informe a
140 mA. NUEVAS: 10 aperturas de ventana al día (20 despertares) y 20
pulsaciones del interruptor al día; tira LED de 12 V y 2 A; 50
cambios de la luz al día; 100 000 ciclos de borrado de la flash;
100 ms de software en el camino por el servidor (Z2M, MQTT y Home
Assistant juntos); VIH = 0,75·VDD.
Imprime un único JSON {clave: texto ya formateado}.
"""
import json
import math
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO / "python"))
from estacion.presupuesto import Ciclo, Fase, autonomia_h  # noqa: E402
from zigbee import radio, trama  # noqa: E402

VAR = {d["variante"]: d for d in json.loads(
    (REPO.parent / "investigacion" / "variantes.json").read_text(
        encoding="utf-8"))}
R = {}


def coma(x, dec=1):
    t = f"{x:,.{dec}f}".replace(",", " ").replace(".", ",")
    t = t if abs(x) >= 10000 else t.replace(" ", "")
    return t.replace("-", "−")


def dias(h):
    d = h / 24
    return "≈ " + (coma(d / 365, 1) + " años" if d > 730
                   else coma(d, 0) + " días")


CPU, RX, TX = 17.0, 25.0, 140.0                     # mA (H2)
DS_H2 = VAR["ESP32-H2"]["deep_sleep"]["valor"]       # µA
CAP, UTIL, AUTO, I_REG = 1000.0, 0.8, 0.02, 5.0
VDD = 3.3
informe = trama.desglose(trama.informe_zcl(
    0x2A, 0, trama.TIPO_S16, trama.temperatura_a_zcl(21.5)))
T_TX = 10 * radio.tiempo_en_aire_us(informe.psdu) / 1e6
DESPIERTO = [Fase("arranque", 0.3, CPU), Fase("red", 1.0, RX),
             Fase("tramas", T_TX, TX)]
Q_DESP = sum(f.carga for f in DESPIERTO)
T_DESP = sum(f.segundos for f in DESPIERTO)
for k, v in (("cpu", f"{CPU:.0f} mA"), ("rx", f"{RX:.0f} mA"),
             ("tx", f"{TX:.0f} mA"), ("ds", f"{DS_H2} µA"),
             ("t_tx", coma(T_TX * 1000, 1) + " ms"),
             ("q_desp", "≈ " + coma(Q_DESP, 1) + " mA·s"),
             ("t_desp", coma(T_DESP, 2) + " s")):
    R["h_" + k] = v

# --- Sensor 74a ---------------------------------------------------------------------
PERIODO = 300
APERTURAS = 10                                   # al día (SUPUESTO)
EXTRA = 2 * APERTURAS * Q_DESP / 86400           # mA de media


def sensor(r_pullup, periodo=PERIODO, cerrada=True):
    pull = VDD / r_pullup * 1e6 if cerrada else 0.0      # µA
    c = Ciclo(periodo, DESPIERTO, {"divisor": 4.2 / 2e6 * 1e6},
              {"chip": DS_H2, "regulador": I_REG, "pull-up": pull})
    return c.corriente_media_ma() + EXTRA


R["pull_1m"] = "≈ " + coma(VDD / 1e6 * 1e6, 1) + " µA"
R["pull_100k"] = "≈ " + coma(VDD / 1e5 * 1e6, 0) + " µA"
R["extra_ventana"] = "≈ " + coma(EXTRA * 1000, 1) + " µA"
for k, r_ in (("1m", 1e6), ("100k", 1e5)):
    im = sensor(r_)
    R[f"s_im_{k}"] = "≈ " + coma(im * 1000, 0) + " µA"
    R[f"s_dias_{k}"] = dias(autonomia_h(im, CAP, UTIL, AUTO))
im_s = sensor(1e6)
R["s_q_ciclo"] = "≈ " + coma(im_s * PERIODO, 1) + " mA·s"
R["s_frac_desp"] = "≈ " + coma(100 * Q_DESP / PERIODO / im_s, 0) + " %"
for per in (60, 900, 3600):
    R[f"s_dias_{per}"] = dias(autonomia_h(sensor(1e6, per), CAP, UTIL,
                                          AUTO))
# Antirrebote del reed: RC con la pull-up
tau = 1e6 * 100e-9
R["tau_reed"] = coma(tau * 1000, 0) + " ms"
R["t_alto_reed"] = "≈ " + coma(tau * math.log(1 / (1 - 0.75)) * 1000, 0) + \
    " ms"
R["tau_pulsador"] = coma(1e5 * 100e-9 * 1000, 0) + " ms"

# --- Interruptor 74c ----------------------------------------------------------------
PULSACIONES = 20                                 # al día (SUPUESTO)


def interruptor(pulsaciones, vigilia_h=24):
    despertares = pulsaciones + 24 / vigilia_h
    i_desp = despertares * Q_DESP / 86400
    i_sueno = (DS_H2 + I_REG) / 1000
    return i_desp + i_sueno


for p in (5, 20, 100):
    im = interruptor(p)
    R[f"i_im_{p}"] = "≈ " + coma(im * 1000, 1) + " µA"
    R[f"i_dias_{p}"] = dias(autonomia_h(im, CAP, UTIL, AUTO))
R["i_frac_sueno_20"] = "≈ " + coma(
    100 * (DS_H2 + I_REG) / 1000 / interruptor(20), 0) + " %"
R["i_dias_sin_auto_20"] = dias(autonomia_h(interruptor(20), CAP, UTIL))
R["aging_h"] = "≈ " + coma(16384 / 60, 0) + " h"
R["aging_dias"] = "≈ " + coma(16384 / 60 / 24, 1) + " días"
R["aging_64"] = "64 min"
R["q_enlace"] = "≈ " + coma(180 * RX, 0) + " mA·s"
R["q_enlace_pulsaciones"] = "≈ " + coma(180 * RX / Q_DESP, 0)

# --- Latencia --------------------------------------------------------------------------
toggle = trama.desglose(bytes([trama.control_zcl(tipo=1, al_cliente=False),
                               0x10, 0x02]))
salto = radio.ciclo_unicast_us(toggle.psdu) / 1000          # ms
R["psdu_toggle"] = f"{toggle.psdu} B"
R["zcl_toggle"] = f"{toggle.zcl} B"
R["salto_ms"] = "≈ " + coma(salto, 2) + " ms"
SOFT = 100.0                                                 # ms (SUPUESTO)
directo = 1 * salto
servidor = 2 * salto + SOFT + 1 * salto
R["lat_directo"] = "≈ " + coma(directo, 1) + " ms"
R["lat_servidor"] = "≈ " + coma(servidor, 0) + " ms"
R["h_soft"] = f"{SOFT:.0f} ms"
R["h_red_ms"] = coma(1000 * DESPIERTO[1].segundos, 0) + " ms"

# --- Luz 74b ----------------------------------------------------------------------------
BITS, GAMMA = 10, 2.2
MAX = 2 ** BITS - 1


def cuentas(n):
    return MAX * (n / 254) ** GAMMA


R["pwm_max"] = str(MAX)
R["g_127"] = "≈ " + coma(100 * (127 / 254) ** GAMMA, 0) + " %"
R["g_1"] = "≈ " + coma(cuentas(1), 4) + " cuentas"
# Primer nivel que da 2 cuentas: los anteriores dan 1 (la línea 26 del
# 74b sube a 1 los que redondean a 0), así que son todos iguales.
primer = next(n for n in range(1, 255) if max(1, round(cuentas(n))) >= 2)
R["g_primer"] = str(primer)
R["g_iguales"] = str(primer - 1)
R["g_lineal_1"] = "≈ " + coma(100 / 254, 2) + " %"
for n in (1, 10, 50, 254):
    R[f"g_c_{n}"] = coma(max(1, round(cuentas(n))), 0)
I_TIRA, RDS, RTH = 2.0, 0.048, 125.0
p = I_TIRA ** 2 * RDS
R["mos_p"] = "≈ " + coma(p * 1000, 0) + " mW"
R["mos_dt"] = "≈ " + coma(p * RTH, 0) + " °C"
R["mos_v"] = "≈ " + coma(I_TIRA * RDS * 1000, 0) + " mV"
R["tira_w"] = coma(12 * I_TIRA, 0) + " W"
R["i_pulldown"] = "≈ " + coma(VDD / 1e5 * 1e6, 0) + " µA"
# NVS: 2 entradas por cambio, 126 por página, 5 páginas
PAG = 0x5000 // 4096
CAMBIOS = 50
borrados_dia = CAMBIOS * 2 / 126 / PAG
R["nvs_paginas"] = str(PAG)
R["nvs_anios"] = "≈ " + coma(100_000 / borrados_dia / 365, 0) + " años"
R["nvs_anios_sin"] = "≈ " + coma(100_000 / (2000 * 2 / 126 / PAG) / 365,
                                 0) + " años"

# --- Ejercicios -----------------------------------------------------------------------
# 6. ¿Cuántas pulsaciones al día gastan lo mismo que dormir?
R["e6_pulsaciones"] = "≈ " + coma((DS_H2 + I_REG) / 1000 * 86400 / Q_DESP,
                                  0)
# 4. Porcentaje con 3,7 V por la recta del 74a
R["e4_pct"] = coma(100 * (3.7 - 3.3) / (4.2 - 3.3), 0) + " %"
# 5. Carga de un día durmiendo
q_sueno_dia = (DS_H2 + I_REG) / 1000 * 86400
R["e5_q_sueno"] = "≈ " + coma(q_sueno_dia, 0) + " mA·s"
# 6. Modo enlace una vez al día
im_enl = interruptor(20) + 180 * RX / 86400
R["e6_im_enlace"] = "≈ " + coma(im_enl * 1000, 0) + " µA"
R["e6_dias_enlace"] = dias(autonomia_h(im_enl, CAP, UTIL, AUTO))
# 7. 12 bits
R["e7_c8"] = coma(cuentas(8), 2) + " cuentas"
MAX12 = 4095
primer12 = next(n for n in range(1, 255)
                if max(1, round(MAX12 * (n / 254) ** GAMMA)) >= 2)
R["e7_umbral10"] = "≈ " + coma(254 * (1.5 / MAX) ** (1 / GAMMA), 1)
R["e7_umbral12"] = "≈ " + coma(254 * (1.5 / MAX12) ** (1 / GAMMA), 2)
R["e7_primer12"] = str(primer12)
R["e7_iguales12"] = str(primer12 - 1)
R["e7_c1_12"] = coma(MAX12 * (1 / 254) ** GAMMA, 3) + " cuentas"
R["e7_cociente"] = coma(80e6 / 20e3, 0)
R["e7_f12"] = "≈ " + coma(80e6 / 4096 / 1000, 1) + " kHz"
# 9. Tira de 5 A
p5 = 5.0 ** 2 * RDS
R["e9_p"] = "≈ " + coma(p5, 1) + " W"
R["e9_dt"] = "≈ " + coma(p5 * RTH, 0) + " °C"
# 8. Router de reserva: un salto más
R["e8_lat"] = "≈ " + coma(2 * salto, 1) + " ms"
# 11. Tramas por hora en la red (3 sensores, 20 pulsaciones)
R["e11_ocupacion"] = "≈ " + coma(100 * (3 * 3600 / PERIODO + 20 / 24) *
                                 radio.ciclo_unicast_us(informe.psdu) /
                                 3.6e9, 4) + " %"

print(json.dumps(R, ensure_ascii=False, indent=1))
