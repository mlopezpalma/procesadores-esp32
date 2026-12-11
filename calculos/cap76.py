"""Capítulo 76 — números calculados de la cámara inteligente.

Imprime un único JSON {clave: texto ya formateado}.

Fuentes:
- Tiempo de invoke() del modelo de personas con ESP-NN: 54 ms en el
  ESP32-S3 y 380 ms en el ESP32, a 240 MHz (README de esp-tflite-micro,
  la misma tabla del capítulo 68).
- Arena de 100 KB + 60 KB del ejemplo person_detection (capítulo 68).
- Memoria al compilar: evidencia-compilacion.json (caso021_compilar).
- LOPDGDD, art. 22.3: supresión en un mes como máximo.

HIPÓTESIS (a medir en placa, y así lo dice el texto):
- 6 ms por imagen para copiar, tapar y reducir (además de la red).
- Falso positivo por imagen vacía: 1 % (q), independiente.
- 20 eventos al día con 3 fotos de media; JPEG de 320 × 240 en gris
  con calidad 80: 12 KB.
- LED rojo con 2,0 V de caída directa.
"""
import json
import math
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO / "python"))

from vigilancia import imagen as I  # noqa: E402
from vigilancia import presupuesto as PR  # noqa: E402
from vigilancia.decision import Parametros  # noqa: E402

EVID = REPO.parent / "evidencia-compilacion.json"
R = {}


def es(x, dec=1):
    t = f"{x:,.{dec}f}".replace(",", " ").replace(".", ",")
    return t if abs(x) >= 10000 else t.replace(" ", "")


par = Parametros()
ANCHO, ALTO, LADO = 320, 240, 96
T_RED_S3, T_RED_ESP32 = 54.0, 380.0           # ms, README
T_PREP = 6.0                                    # ms, HIPÓTESIS
PERIODO = 200.0                                 # ms, vision.cpp

# --- Imagen y memoria ---------------------------------------------------------------
qvga = ANCHO * ALTO
R["qvga_b"] = f"{es(qvga, 0)} B"
R["qvga_kb"] = f"{es(qvga / 1024, 0)} KB"
R["vga565_kb"] = f"{es(640 * 480 * 2 / 1024, 0)} KB"
R["vga_gris_kb"] = f"{es(640 * 480 / 1024, 0)} KB"
R["entrada_b"] = f"{es(LADO * LADO, 0)} B"
R["factor"] = es(240 / LADO, 1)
bloques = I.tamanos_de_bloque(240, LADO)
R["bloques_2"] = str(bloques.count(2))
R["bloques_3"] = str(bloques.count(3))
R["recorte_px"] = f"{(ANCHO - ALTO) // 2} px"
# cinco búferes de QVGA en PSRAM: 2 de la cámara, el cuadro y 2 fotos
R["psram_kb"] = f"{es(5 * qvga / 1024, 0)} KB"
R["psram_frac"] = f"≈ {es(100 * 5 * qvga / (8 * 1024 ** 2), 1)} %"
R["arena_kb"] = "160 KB"
zonas = [(0, 0, 320, 40), (260, 40, 60, 80)]
import numpy as np  # noqa: E402
tapados = I.enmascarar(np.zeros((ALTO, ANCHO), np.uint8), zonas)
R["tapados_px"] = es(tapados, 0)
R["tapados_frac"] = f"≈ {es(100 * tapados / qvga, 1)} %"

ev = json.loads(EVID.read_text())
for r in ev["resultados"]:
    if r["proyecto"] == "76a-camara-inteligente" and r["entorno"] == \
            "esp32s3":
        R["ram_75a"] = f"{es(r['ram'][0] / 1024, 1)} KB"
        R["ram_75a_frac"] = f"{es(100 * r['ram'][0] / r['ram'][1], 0)} %"
        R["flash_75a"] = f"{es(r['flash'][0] / 1024 ** 2, 2)} MB"
        R["flash_75a_frac"] = \
            f"{es(100 * r['flash'][0] / r['flash'][1], 0)} %"

# --- Tiempo: núcleo 1 ---------------------------------------------------------------
t_ciclo = T_RED_S3 + T_PREP
R["t_ciclo"] = f"{es(t_ciclo, 0)} ms"
R["ocupacion_s3"] = f"{es(100 * PR.ocupacion(PERIODO, t_ciclo), 0)} %"
R["fps_max_s3"] = f"≈ {es(1000 / t_ciclo, 1)}"
mejor, peor = PR.latencia_inicio_ms(par, PERIODO, t_ciclo)
R["lat_mejor"] = f"{es(mejor, 0)} ms"
R["lat_peor"] = f"{es(peor, 0)} ms"
# ESP32-CAM: la red sola ya pasa del periodo
t_esp = T_RED_ESP32 + T_PREP
R["t_ciclo_esp32"] = f"{es(t_esp, 0)} ms"
per_esp = 400.0
m2, p2 = PR.latencia_inicio_ms(par, per_esp, t_esp)
R["lat_esp32_mejor"] = f"{es(m2 / 1000, 2)} s"
R["lat_esp32_peor"] = f"{es(p2 / 1000, 2)} s"
R["ocupacion_esp32"] = f"{es(100 * PR.ocupacion(per_esp, t_esp), 0)} %"
# un solo núcleo con red y WiFi: no hay medida; se dice cualitativamente

# --- Falsas alarmas -----------------------------------------------------------------
Q = 0.01
analisis_dia = 86400 * 1000 / PERIODO
R["analisis_dia"] = es(analisis_dia, 0)
R["q"] = "1 %"
f1 = PR.tasa_falsas(Q, 1, 1) * analisis_dia
f35 = PR.tasa_falsas(Q, 3, 5) * analisis_dia
R["falsas_k1"] = f"{es(f1, 0)}"
R["falsas_k35"] = f"≈ {es(f35, 1)}"
R["falsas_ratio"] = f"≈ {es(f1 / f35, 0)}"
R["falsas_k35_aprox"] = \
    f"≈ {es(PR.tasa_falsas_aprox(Q, 3, 5) * analisis_dia, 1)}"
R["falsas_k23"] = f"≈ {es(PR.tasa_falsas(Q, 2, 3) * analisis_dia, 0)}"
R["falsas_k55"] = f"≈ {es(PR.tasa_falsas(Q, 5, 5) * analisis_dia, 5)}"
R["falsas_dias_k35"] = f"≈ {es(1 / f35, 1)} días" if f35 < 1 else \
    f"≈ {es(24 / f35, 1)} h"

# --- Almacenamiento y tráfico -------------------------------------------------------
EV_DIA, FOTOS, KB = 20, 3, 12
R["ev_dia"], R["fotos_ev"], R["kb_foto"] = str(EV_DIA), str(FOTOS), \
    f"{KB} KB"
R["fotos_7s"] = str(PR.fotos_por_evento(par, 7))
R["fotos_60s"] = str(PR.fotos_por_evento(par, 60))
R["sd_7"] = f"≈ {es(PR.almacenamiento_mb(EV_DIA, FOTOS, KB, 7), 1)} MB"
R["sd_30"] = f"≈ {es(PR.almacenamiento_mb(EV_DIA, FOTOS, KB, 30), 1)} MB"
R["sd_dia"] = f"≈ {es(PR.almacenamiento_mb(EV_DIA, FOTOS, KB, 1), 2)} MB"
# vídeo continuo a 5 imágenes/s durante 7 días, para comparar
R["sd_continuo_7"] = \
    f"≈ {es(5 * 86400 * 7 * KB / 1024 ** 2, 1)} GB"
R["factor_continuo"] = f"≈ {es(5 * 86400 / (EV_DIA * FOTOS), 0)}"
R["trafico_dia"] = f"≈ {es(PR.trafico_mb_dia(EV_DIA, FOTOS, KB), 2)} MB"
R["trafico_estado"] = \
    f"≈ {es(PR.trafico_mb_dia(0, 0, 0) * 1024, 0)} KB"
R["compresion"] = f"≈ {es(qvga / (KB * 1024), 1)}"
R["max_fotos_dia"] = es(86400 / (par.entre_fotos_ms / 1000), 0)

# --- Web y montaje ------------------------------------------------------------------
R["base64_largo"] = str(4 * math.ceil(len("camara:cambia-esto") / 3))
R["i_led"] = f"≈ {es((3.3 - 2.0) / 330 * 1000, 1)} mA"
R["pullup_ua"] = "—"

# --- Ejercicios ---------------------------------------------------------------------
# E3: periodo de 100 ms en el S3
m3, p3 = PR.latencia_inicio_ms(par, 100, t_ciclo)
R["e3_mejor"], R["e3_peor"] = f"{es(m3, 0)} ms", f"{es(p3, 0)} ms"
R["e3_ocupacion"] = f"{es(100 * PR.ocupacion(100, t_ciclo), 0)} %"
# E4: falsas con q = 2 % y k = 3 de 5
R["e4_falsas"] = f"≈ {es(PR.tasa_falsas(0.02, 3, 5) * analisis_dia, 0)}"
R["e4_aprox"] = \
    f"≈ {es(PR.tasa_falsas_aprox(0.02, 3, 5) * analisis_dia, 0)}"
# E5: tarjeta de 32 GB con vídeo continuo
dias = 32 * 1024 ** 3 / (5 * 86400 * KB * 1024)
R["e5_dias"] = f"≈ {es(dias, 1)} días"
# E6: evento de 3 s y de 9 s
R["e6_3s"] = str(PR.fotos_por_evento(par, 3))
R["e6_9s"] = str(PR.fotos_por_evento(par, 9))
# E10: 4 cámaras, 50 eventos, 5 fotos de 20 KB al día cada una
R["e10_mb_dia"] = \
    f"≈ {es(4 * PR.trafico_mb_dia(50, 5, 20), 1)} MB"
R["e10_sd_7"] = f"≈ {es(PR.almacenamiento_mb(50, 5, 20, 7), 0)} MB"

# E2: 0,65 tres veces, 0,45 durante 8 s y 0,10 después
from vigilancia.decision import FIN, FOTO, INICIO, Decision, Entrada  # noqa: E402
ps2 = [0.65] * 3 + [0.45] * 40 + [0.10] * 40
d2, acc = Decision(par), []
for i, p in enumerate(ps2):
    acc.append((i * 200, d2.paso(Entrada(i * 200, p))))
ini2 = [t for t, a in acc if a & INICIO][0]
fin2 = [t for t, a in acc if a & FIN][0]
ultima = (3 + 40 - 1) * 200
R["e2_inicio"] = f"{es(ini2, 0)} ms"
R["e2_n_inicio"] = str(ini2 // 200 + 1)
R["e2_fotos"] = str(sum(1 for _, a in acc if a & FOTO))
R["e2_ultima"] = f"{es(ultima / 1000, 1)} s"
R["e2_fin"] = f"{es(fin2 / 1000, 1)} s"
R["e2_dur"] = f"{es((fin2 - ini2) / 1000, 0)} s"
# E7: tercera zona
z3 = zonas + [(0, 200, 80, 40)]
t3 = I.enmascarar(np.zeros((ALTO, ANCHO), np.uint8), z3)
R["e7_px"] = es(t3, 0)
R["e7_nueva"] = es(80 * 40, 0)
R["e7_frac"] = f"≈ {es(100 * t3 / qvga, 1)} %"
# E4: aproximación por análisis
R["e4_por_analisis"] = f"≈ {es(PR.tasa_falsas_aprox(0.02, 3, 5) * 1e5, 1)}·10⁻⁵"

print(json.dumps(R, ensure_ascii=False))
