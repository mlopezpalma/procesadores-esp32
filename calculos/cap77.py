"""Capítulo 77 — números calculados del registrador con IA.

Imprime un único JSON {clave: texto ya formateado}.

Fuentes (las mismas del capítulo 44 y del 69):
- ESP32-C3, hoja de datos v2.5: CPU a 160 MHz con la radio apagada,
  23 mA (tabla 5-8); RX, 84 mA, y TX de 802.11b a 21 dBm, 335 mA
  (tabla 5-7). Deep sleep: investigacion/variantes.json.
- ICM-42688-P, hoja de datos DS-000347 v1.7, §3.3.1: acelerómetro en
  bajo ruido, 0,28 mA; los seis ejes, 0,88 mA; dormido, 7,5 µA.
- Trama ESP-NOW: 43 B de cabeceras; 802.11b a 1 Mbit/s con preámbulo
  largo de 192 µs (python/espnow/trama.py, capítulo 44).
- Memoria al compilar: evidencia-compilacion.json.

HIPÓTESIS (a medir en placa): 40 ms de arranque, 12 ms de análisis
de las cuatro ventanas, 30 ms de radio esperando el ACK, regulador de
5 µA, batería LiPo de 1000 mAh al 80 % y a 3,7 V, 2 anomalías al día,
autodescarga del 2 % al mes (capítulo de bajo consumo).
"""
import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO / "python"))

from espnow.trama import SOBRECARGA, tiempo_en_aire_us  # noqa: E402
from estacion.presupuesto import periodo_minimo  # noqa: E402
from registrador import presupuesto as P  # noqa: E402

VARIANTES = REPO.parent / "investigacion" / "variantes.json"
EVID = REPO.parent / "evidencia-compilacion.json"
R = {}


def es(x, dec=1):
    t = f"{x:,.{dec}f}".replace(",", " ").replace(".", ",")
    return t if abs(x) >= 10000 else t.replace(" ", "")


datos = {v["variante"]: v for v in json.loads(VARIANTES.read_text(
    encoding="utf-8"))}
H = P.Hipotesis(ua_sueno_chip=datos["ESP32-C3"]["deep_sleep"]["valor"])
assert H == P.H, "la hipótesis por omisión no es la del texto"
CAP, UTIL, PER, LAT, ANOM = 1000.0, 0.8, 60.0, 60, 2.0

# --- La señal y los datos en bruto -------------------------------------------------
R["bruto_bs"] = f"{es(1000 * 2, 0)} B/s"
R["evento_b"] = "20 B"
R["carga_frac"] = f"≈ {es(100 * 20 / (SOBRECARGA + 20), 0)} %"
R["sobrecarga"] = f"{SOBRECARGA} B"
R["aire_20"] = f"{es(tiempo_en_aire_us(20), 0)} µs"
R["aire_250"] = f"{es(tiempo_en_aire_us(250), 0)} µs"
R["aire_128"] = f"{es(tiempo_en_aire_us(128), 0)} µs"
R["canal_20"] = f"≈ {es(P.ciclo_canal_us(20), 0)} µs"
R["canal_250"] = f"≈ {es(P.ciclo_canal_us(250), 0)} µs"

# --- Fases de un despertar ---------------------------------------------------------
for f in P.fases_medida(H):
    k = {"arranque": "f1", "muestreo": "f2", "análisis": "f3"}[f.nombre]
    R[f"{k}_t"] = f"{es(f.segundos * 1000, 0)} ms"
    R[f"{k}_i"] = f"{es(f.ma, 2)} mA"
    R[f"{k}_q"] = f"{es(f.carga, 2)} mA·s"
q_med = sum(f.carga for f in P.fases_medida(H))
t_med = sum(f.segundos for f in P.fases_medida(H))
R["q_medida"] = f"{es(q_med, 1)} mA·s"
R["t_activo"] = f"{es(t_med * 1000, 0)} ms"
q_env = P.carga_envio_mas(20, H)
R["q_envio"] = f"≈ {es(q_env, 2)} mA·s"
R["q_envio_frac"] = f"≈ {es(100 * q_env / q_med, 0)} %"
R["ds_c3"] = f"{H.ua_sueno_chip:g} µA"
R["ua_divisor"] = f"≈ {es(H.ua_divisor, 2)} µA"
R["ua_dormido_total"] = \
    f"≈ {es(H.ua_sueno_chip + H.ua_regulador + H.ua_sensor_dormido + H.ua_divisor, 1)} µA"
c = P.ciclo_base(PER, H)
cargas = c.cargas()
total = c.carga_total()
R["q_ciclo"] = f"≈ {es(total, 1)} mA·s"
R["frac_muestreo"] = f"≈ {es(100 * cargas['muestreo'] / total, 0)} %"
R["frac_sueno"] = f"≈ {es(100 * (cargas['chip'] + cargas['regulador'] + cargas['sensor'] + cargas['divisor']) / total, 1)} %"

# --- Corriente media y autonomía ---------------------------------------------------
env = P.envios_dia_eventos(PER, LAT, ANOM)
R["envios_dia"] = es(env, 0)
i60 = P.corriente_media_ma(PER, env, 20, H)
R["i_media_60"] = f"≈ {es(i60 * 1000, 0)} µA"
R["i_radio_60"] = f"≈ {es(env * q_env / 86400 * 1000, 2)} µA"
R["dias_60"] = f"≈ {es(P.autonomia_dias(PER, env), 0)} días"
R["dias_60_auto"] = \
    f"≈ {es(P.autonomia_dias(PER, env, autodescarga_mes=0.02), 0)} días"
for per in (300, 600):
    e2 = P.envios_dia_eventos(per, max(1, int(3600 / per)), ANOM)
    R[f"i_media_{per}"] = \
        f"≈ {es(P.corriente_media_ma(per, e2, 20, H) * 1000, 0)} µA"
    R[f"dias_{per}"] = f"≈ {es(P.autonomia_dias(per, e2), 0)} días"
    R[f"dias_{per}_auto"] = f"≈ {es(P.autonomia_dias(per, e2, autodescarga_mes=0.02), 0)} días"
# periodo mínimo para un año con 1000 mAh al 80 %
i_obj = CAP * UTIL / (365 * 24)
fases = P.fases_medida(H)
tmin = periodo_minimo(fases, {"divisor": H.ua_divisor},
                      {"chip": H.ua_sueno_chip,
                       "regulador": H.ua_regulador,
                       "sensor": H.ua_sensor_dormido}, i_obj)
R["i_un_anio"] = f"≈ {es(i_obj * 1000, 0)} µA"
R["periodo_un_anio"] = f"≈ {es(tmin / 60, 1)} min"

# Comprobación de orden de magnitud: 1 s a 23 mA cada 60 s
chk_i = 23.0 / 60
R["chk_i"] = f"≈ {es(chk_i, 2)} mA"
R["chk_h"] = f"≈ {es(CAP * UTIL / chk_i, 0)} h"
R["chk_dias"] = f"≈ {es(CAP * UTIL / chk_i / 24, 0)} días"

# --- Falsas alarmas del nodo: ventana → despertar → aviso ----------------------------
# El umbral del error es el percentil 99,5 de la validación (normalizacion.h):
# una ventana sana se sale con p ≈ 0,5 % (supuesto: ventanas independientes).
import math  # noqa: E402
p_v = 0.005
p_d = sum(math.comb(4, k) * p_v ** k * (1 - p_v) ** (4 - k)
          for k in range(2, 5))
p_a = p_d ** 2                       # dos despertares anómalos seguidos
R["p_ventana"] = "0,5 %"
R["p_despertar"] = f"≈ {es(p_d * 1e4, 1)}·10⁻⁴"
R["p_aviso"] = f"≈ {es(p_a * 1e8, 1)}·10⁻⁸"
R["despertares_anio"] = es(365 * 86400 / PER, 0)
R["falsos_anio"] = f"≈ {es(p_a * 365 * 86400 / PER, 3)}"
R["falsos_1de4_anio"] = \
    f"≈ {es((1 - (1 - p_v) ** 4) ** 2 * 365 * 86400 / PER, 0)}"
R["puntos_anio_6"] = es(6 * P.envios_dia_eventos(PER, LAT, ANOM) * 365, 0)

# --- Tres estrategias --------------------------------------------------------------
for s in P.estrategias(CAP, UTIL, PER, LAT, ANOM, h=H):
    k = {"en bruto": "bruto", "bandas": "bandas",
         "eventos": "eventos"}[s.nombre]
    kb = s.bytes_dia / 1024
    R[f"{k}_bytes"] = f"{es(kb / 1024, 1)} MB" if kb > 1024 else \
        f"{es(kb, 1)} KB"
    R[f"{k}_tramas"] = es(s.tramas_dia, 0)
    R[f"{k}_aire"] = f"{es(s.aire_s_dia, 1)} s" if s.aire_s_dia >= 1 \
        else f"{es(s.aire_s_dia * 1000, 0)} ms"
    R[f"{k}_i"] = f"≈ {es(s.i_media_ma, 1)} mA" if s.i_media_ma >= 1 \
        else f"≈ {es(s.i_media_ma * 1000, 0)} µA"
    R[f"{k}_dias"] = f"≈ {es(s.autonomia_dias, 1)} días" \
        if s.autonomia_dias < 10 else f"≈ {es(s.autonomia_dias, 0)} días"
    if k == "bruto":
        bruto = s
    if k == "eventos":
        eventos = s
    if k == "bandas":
        bandas = s
R["ahorro_bytes"] = f"≈ {es(bruto.bytes_dia / eventos.bytes_dia, 0)}"
R["ahorro_aire"] = f"≈ {es(bruto.aire_s_dia / eventos.aire_s_dia, 0)}"
R["ahorro_aire_bandas"] = \
    f"≈ {es(bandas.aire_s_dia / eventos.aire_s_dia, 0)}"
R["bruto_ocup_1"] = f"≈ {es(100 * bruto.aire_s_dia / 86400, 1)} %"
R["bruto_nodos_max"] = es(int(86400 / bruto.aire_s_dia), 0)
R["eventos_ocup_20"] = \
    f"≈ {es(100 * 20 * eventos.aire_s_dia / 86400, 5)} %"

# --- Memoria al compilar ------------------------------------------------------------
ev = json.loads(EVID.read_text())
for r in ev["resultados"]:
    if r["entorno"] == "esp32c3" and r["proyecto"] in (
            "77a-registrador-nodo", "77b-registrador-pasarela"):
        k = "nodo" if "nodo" in r["proyecto"] else "pasarela"
        R[f"ram_{k}"] = f"{es(r['ram'][0] / 1024, 1)} KB"
        R[f"flash_{k}"] = f"{es(r['flash'][0] / 1024, 0)} KB"

# --- Latencias de aviso -------------------------------------------------------------
R["aviso_min"] = f"{es(2 * PER / 60, 0)} min"
R["normal_min"] = f"{es(3 * PER / 60, 0)} min"
R["silencio_h"] = "2 h"

# --- Ejercicios ---------------------------------------------------------------------
# E3: 20 B a 2 Mbit/s (sin cambiar el preámbulo)
R["e3_aire"] = f"{es(tiempo_en_aire_us(20, 2.0), 0)} µs"
# E4: periodo de 30 s
e4 = P.envios_dia_eventos(30, 120, ANOM)
R["e4_i"] = f"≈ {es(P.corriente_media_ma(30, e4, 20, H) * 1000, 0)} µA"
R["e4_dias"] = f"≈ {es(P.autonomia_dias(30, e4), 0)} días"
# E5: 50 anomalías al día
e5 = P.envios_dia_eventos(PER, LAT, 50)
R["e5_envios"] = es(e5, 0)
R["e5_dias"] = f"≈ {es(P.autonomia_dias(PER, e5), 0)} días"
# E6: divisor de 100 kΩ + 100 kΩ
h6 = P.Hipotesis(ua_divisor=3.7 / 0.2)
R["e6_ua"] = f"≈ {es(h6.ua_divisor, 1)} µA"
R["e6_dias"] = \
    f"≈ {es(P.autonomia_dias(PER, env, h=h6), 0)} días"
# E9 (diseño): muestreo de 0,5 s en vez de 1 s (2 ventanas)
h9 = P.Hipotesis(t_muestreo_s=0.512, t_analisis_s=0.006)
R["e9_dias"] = f"≈ {es(P.autonomia_dias(PER, env, h=h9), 0)} días"
# E10: muestreo con la CPU a 2 mA (dormida entre muestras; supuesto)
h10 = P.Hipotesis(i_cpu_ma=23.0)
fases10 = [P.Fase("arranque", H.t_arranque_s, H.i_cpu_ma),
           P.Fase("muestreo", H.t_muestreo_s, 2.0 + H.i_acel_ma),
           P.Fase("análisis", H.t_analisis_s, H.i_cpu_ma)]
q10 = sum(f.carga for f in fases10)
dorm = (H.ua_sueno_chip + H.ua_regulador + H.ua_sensor_dormido) / 1000
i10 = (q10 + dorm * (PER - t_med) + H.ua_divisor / 1000 * PER) / PER \
    + env * q_env / 86400
R["e10_i"] = f"≈ {es(i10 * 1000, 0)} µA"
R["e10_dias"] = f"≈ {es(CAP * UTIL / i10 / 24, 0)} días"

# E1: un evento de ejemplo, byte a byte
from registrador import evento as EV  # noqa: E402
ej = EV.Evento(EV.ANOMALIA, 3, 7, 1234, 182, 61, 3912, 1100).bytes()
R["e1_hex"] = " ".join(f"{b:02x}" for b in ej)
R["e1_error"] = es(182 / 100, 2)
R["e1_rms"] = f"{es(61 / 1000, 3)} g"
R["e1_bat"] = f"{es(3912 / 1000, 3)} V"
R["e1_desp_h"] = f"≈ {es(1234 * PER / 3600, 1)} h"
# E2: fracción de datos en las tramas de 20 y 250 B
R["e2_frac_250"] = f"≈ {es(100 * 250 / (SOBRECARGA + 250), 0)} %"
R["e2_aire_bit"] = f"{es(8 / 1.0, 0)} µs"
R["e2_us_byte_20"] = f"≈ {es(tiempo_en_aire_us(20) / 20, 1)} µs"
R["e2_us_byte_250"] = f"≈ {es(tiempo_en_aire_us(250) / 250, 1)} µs"
# E5: diferencia de autonomía con 50 anomalías al día
d2, d50 = P.autonomia_dias(PER, env), P.autonomia_dias(PER, e5)
R["e5_dias_1d"] = f"{es(d50, 1)} días"
R["e2a_dias_1d"] = f"{es(d2, 1)} días"
R["e5_baja"] = f"≈ {es(100 * (d2 - d50) / d2, 1)} %"
# E10: reparto de la carga del ciclo con la CPU a 2 mA
q_sueno10 = dorm * (PER - t_med)
q_div10 = H.ua_divisor / 1000 * PER
q_rad10 = env * q_env / 86400 * PER
tot10 = q10 + q_sueno10 + q_div10 + q_rad10
R["e10_q"] = f"≈ {es(tot10, 2)} mA·s"
R["e10_frac_mues"] = f"≈ {es(100 * fases10[1].carga / tot10, 0)} %"
R["e10_frac_arr"] = \
    f"≈ {es(100 * (fases10[0].carga + fases10[2].carga) / tot10, 0)} %"
R["e10_frac_sueno"] = f"≈ {es(100 * (q_sueno10 + q_div10) / tot10, 0)} %"
R["e10_frac_radio"] = f"≈ {es(100 * q_rad10 / tot10, 1)} %"

# E3: parte del preámbulo
R["e3_pre_frac_1"] = f"≈ {es(100 * 192 / tiempo_en_aire_us(20), 0)} %"
R["e3_pre_frac_2"] = \
    f"≈ {es(100 * 192 / tiempo_en_aire_us(20, 2.0), 0)} %"

print(json.dumps(R, ensure_ascii=False))
