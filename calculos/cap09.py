"""Capítulo 9 — Memoria, archivos y bajo consumo: números del texto.

1) Tamaños de la tabla de particiones del proyecto 09a (se lee el .csv).
2) Autonomía con batería de un nodo que duerme en deep sleep y despierta
   para medir y enviar. Las corrientes de deep sleep salen de
   investigacion/variantes.json; el resto son HIPÓTESIS declaradas aquí
   (se sustituyen por medidas en placa cuando existan).
Imprime un único JSON {clave: texto ya formateado}.
"""
import csv
import json
from pathlib import Path

LIBRO = Path(__file__).resolve().parents[2]
VARIANTES = LIBRO / "investigacion" / "variantes.json"
CSV = LIBRO / "repo" / "proyectos" / "09a-particiones-y-nvs" / "particiones.csv"


def f(x, dec=1):
    return f"{x:,.{dec}f}".replace(",", " ").replace(".", ",")


R = {}

# --- 1. Tabla de particiones ----------------------------------------------
filas = [r for r in csv.reader(l for l in CSV.read_text(encoding="utf-8").splitlines()
                               if l.strip() and not l.startswith("#"))]
fin = 0
for nombre, tipo, sub, desp, tam in ([c.strip() for c in r] for r in filas):
    d, t = int(desp, 16), int(tam, 16)
    assert d >= fin, f"{nombre} se solapa con la anterior"
    if tipo == "app":
        assert d % 0x10000 == 0, f"{nombre}: una app debe empezar en múltiplo de 64 KB"
    fin = d + t
    R[f"part_{nombre}_kb"] = f(t / 1024, 0) + " KB"
    R[f"part_{nombre}_desp"] = f"0x{d:X}"
R["part_fin"] = f"0x{fin:X}"
R["part_fin_mb"] = f(fin / 1024 / 1024, 0) + " MB"
R["nvs_sectores"] = f(int(filas[0][4], 16) / 4096, 0)
reg = int([r for r in filas if r[0].strip() == "registro"][0][4], 16)
R["registro_entradas"] = f(reg // 16, 0)
R["registro_sectores"] = f(reg // 4096, 0)
R["registros_por_sector"] = f(4096 // 16, 0)
# Desgaste: un registro cada 10 min; ciclos de borrado de la flash SUPUESTOS en 100 000.
dias_por_borrado = reg // 16 * 10 / 60 / 24
R["registro_dias_borrado"] = "≈ " + f(dias_por_borrado, 0) + " días"
R["registro_anios_desgaste"] = "≈ " + f(dias_por_borrado * 100_000 / 365, 0) + " años"

# --- 2. Autonomía con batería ---------------------------------------------
datos = {d["variante"]: d for d in json.loads(VARIANTES.read_text(encoding="utf-8"))}
# HIPÓTESIS (todas a medir en placa):
CAP_MAH = 1000        # batería LiPo nominal
UTIL = 0.8            # fracción aprovechable (tensión de corte, temperatura, envejecimiento)
I_REG_UA = 5.0        # corriente de reposo del regulador de bajo consumo
FASES = [             # (nombre, duración s, corriente media mA)
    ("arranque y medida", 0.25, 30.0),
    ("WiFi: conexión y envío", 1.5, 100.0),
]
AUTODESC = 0.02       # autodescarga de la LiPo por mes (fracción)
R["h_cap"] = f(CAP_MAH, 0) + " mAh"
R["h_util"] = f(UTIL * 100, 0) + " %"
R["h_ireg"] = f(I_REG_UA, 0) + " µA"
for i, (nombre, t, i_ma) in enumerate(FASES, 1):
    R[f"h_t{i}"] = f(t, 2) + " s"
    R[f"h_i{i}"] = f(i_ma, 0) + " mA"
R["h_autodesc"] = f(AUTODESC * 100, 0) + " % al mes"


def autonomia(periodo_s, i_sueno_ua, fases=FASES, autodesc=0.0):
    """Devuelve (carga por ciclo mA·s, corriente media mA, horas)."""
    t_act = sum(t for _, t, _ in fases)
    q_act = sum(t * i for _, t, i in fases)
    i_dormido = (i_sueno_ua + I_REG_UA) / 1000
    i_media = (q_act + i_dormido * (periodo_s - t_act)) / periodo_s
    i_media += autodesc * CAP_MAH / (30 * 24)        # autodescarga como corriente equivalente
    return q_act, i_media, CAP_MAH * UTIL / i_media


i_c3 = datos["ESP32-C3"]["deep_sleep"]["valor"]
R["ds_c3"] = f(i_c3, 0) + " µA"
q, im, h = autonomia(600, i_c3)
R["q_ciclo"] = f(q, 1) + " mA·s"
R["i_media_10min"] = "≈ " + f(im * 1000, 0) + " µA"
R["dias_10min"] = "≈ " + f(h / 24, 0) + " días"
t_act = sum(t for _, t, _ in FASES)
R["t_activo"] = f(t_act, 2) + " s"
R["frac_activa_tiempo"] = "≈ " + f(100 * t_act / 600, 2) + " %"
R["frac_activa_carga"] = "≈ " + f(100 * q / 600 / im, 0) + " %"
R["i_dormido_total"] = f(i_c3 + I_REG_UA, 0) + " µA"
_, im_a, h_a = autonomia(600, i_c3, autodesc=AUTODESC)
R["i_autodesc_eq"] = "≈ " + f(AUTODESC * CAP_MAH / (30 * 24) * 1000, 0) + " µA"
R["dias_10min_autodesc"] = "≈ " + f(h_a / 24, 0) + " días"
for per, nombre in ((60, "1min"), (3600, "1h")):
    _, im2, h2 = autonomia(per, i_c3)
    R[f"i_media_{nombre}"] = "≈ " + f(im2 * 1000, 0) + " µA"
    R[f"dias_{nombre}"] = "≈ " + f(h2 / 24, 0) + " días"
# Caso límite: periodo infinito -> solo sueño + regulador.
h_lim = CAP_MAH * UTIL / ((i_c3 + I_REG_UA) / 1000)
R["anios_limite"] = "≈ " + f(h_lim / 24 / 365, 1) + " años"
# Variante con ESP-NOW en lugar de WiFi (SUPUESTO: 0,1 s a 100 mA en vez de 1,5 s).
fases_now = [FASES[0], ("ESP-NOW", 0.1, 100.0)]
_, im_n, h_n = autonomia(600, i_c3, fases=fases_now)
R["i_media_espnow"] = "≈ " + f(im_n * 1000, 0) + " µA"
R["dias_espnow"] = "≈ " + f(h_n / 24, 0) + " días"
# Agrupar: medir cada 10 min pero enviar 6 medidas juntas cada hora.
q_med = FASES[0][1] * FASES[0][2]
q_env = FASES[1][1] * FASES[1][2]
i_dorm = (i_c3 + I_REG_UA) / 1000
im_g = (6 * q_med + q_env + i_dorm * (3600 - 6 * FASES[0][1] - FASES[1][1])) / 3600
R["i_media_agrupado"] = "≈ " + f(im_g * 1000, 0) + " µA"
R["dias_agrupado"] = "≈ " + f(CAP_MAH * UTIL / im_g / 24, 0) + " días"
R["ratio_agrupado"] = "≈ " + f(im / im_g, 1)
# Misma cuenta con el deep sleep de cada variante (hoja de datos vía variantes.json).
for v in ("ESP32", "ESP32-S3", "ESP32-C3", "ESP32-C6", "ESP32-H2"):
    i_v = datos[v]["deep_sleep"]["valor"]
    k = v.replace("ESP32-", "").replace("ESP32", "esp32").lower()
    _, im_v, h_v = autonomia(600, i_v)
    _, _, h_vh = autonomia(3600, i_v)
    R[f"ds_{k}"] = f(i_v, 0) + " µA"
    R[f"dias_10min_{k}"] = "≈ " + f(h_v / 24, 0)
    R[f"dias_1h_{k}"] = "≈ " + f(h_vh / 24, 0)
# Ejercicio: pila CR2032 (SUPUESTO 220 mAh) solo durmiendo con el C3.
R["cr2032_anios"] = "≈ " + f(220 * UTIL / ((i_c3 + I_REG_UA) / 1000) / 24 / 365, 1) + " años"

# --- Soluciones de los ejercicios (soluciones/09.md) ---------------------
import math
suma_kb = 0
for nombre, tipo, sub, desp, tam in ([c.strip() for c in r] for r in filas):
    R[f"e1_sect_{nombre}"] = f(int(tam, 16) / 4096, 0)
    suma_kb += int(tam, 16) / 1024
R["e1_suma_kb"] = f(suma_kb, 0) + " KB"
R["e1_total_kb"] = f(suma_kb + 0x9000 / 1024, 0) + " KB"
R["e2_escrituras_dia"] = f(24 * 60, 0)
R["e2_escrituras_dia_s"] = f(24 * 3600, 0)
R["e7_lecturas"] = f(math.ceil(math.log2(reg // 16 + 1)), 0)
_, im30, h30 = autonomia(1800, i_c3)
R["e8_i"] = "≈ " + f(im30 * 1000, 0) + " µA"
R["e8_dias"] = "≈ " + f(h30 / 24, 0) + " días"
R["e8_q"] = R["q_ciclo"]
# Ej. 9: H2, 7 µA + 5 µA, 0,05 s a 20 mA cada 300 s, CR2032 de 220 mAh (80 %).
i_h2 = datos["ESP32-H2"]["deep_sleep"]["valor"]
q9 = 0.05 * 20.0
i_dorm9 = (i_h2 + I_REG_UA) / 1000
im9 = (q9 + i_dorm9 * (300 - 0.05)) / 300
R["e9_q"] = f(q9, 1) + " mA·s"
R["e9_qd"] = "≈ " + f(i_dorm9 * (300 - 0.05), 2) + " mA·s"
R["e9_i"] = "≈ " + f(im9 * 1000, 1) + " µA"
R["e9_anios"] = "≈ " + f(220 * UTIL / im9 / 24 / 365, 1) + " años"
R["e9_frac_dormido"] = f"≈ {round(100 * i_dorm9 * (300 - 0.05) / (im9 * 300)):d} %"
# Ej. 10: una medida por minuto, 16 bytes, una semana.
n10 = 7 * 24 * 60
R["e10_medidas"] = f(n10, 0)
R["e10_bytes"] = f(n10 * 16, 0) + " B"
R["e10_kb"] = "≈ " + f(n10 * 16 / 1024, 1) + " KB"
R["e10_frac"] = f"≈ {round(100 * n10 * 16 / (int([r for r in filas if r[0].strip() == 'littlefs'][0][4], 16))):d} %"
R["e12_periodo"] = f(20 * 50 / 1000, 0) + " s"

print(json.dumps(R, ensure_ascii=False))
