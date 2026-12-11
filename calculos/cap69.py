"""Capítulo 69 — IA dentro del ESP32 (TinyML) con otros sensores.

Imprime un único JSON {clave: texto ya formateado} que el capítulo
cita con {=cap69.clave}.

Fuentes e hipótesis:
- Modelos propios: python/tinyml/modelos/gestos.* y vibraciones.*
  (datos SINTÉTICOS de tinyml/datos.py, semilla fija).
- Muestreo: 50 Hz y 64 muestras (gestos); 1 kHz y 256 muestras
  (vibraciones, la frecuencia del ICM-42688-P del proyecto 21d).
- Energía: 0,12 W con la CPU despierta y trabajando es una HIPÓTESIS
  del orden de las hojas de datos, no una medida.
- Falsas alarmas con 3 ventanas seguidas: se SUPONE que las ventanas
  son independientes, lo que no es cierto del todo con datos reales.
- ESP-SR: 16 kHz, 16 bits, mono (documentación de WakeNet); tamaño de
  srmodels.bin y de la partición «model» de esp_sr_16.csv, del núcleo.
- micro_speech: 49 × 40 rasgos (README del ejemplo de tflite-micro).
- Memoria medida al compilar: evidencia-compilacion.json.
"""
import json
import sys
from pathlib import Path

import numpy as np

AQUI = Path(__file__).resolve().parent
REPO = AQUI.parent
sys.path.insert(0, str(REPO / "python"))
from tinyml import datos, int8  # noqa: E402

MOD = REPO / "python" / "tinyml" / "modelos"
EVID = REPO.parent / "evidencia-compilacion.json"
SR = Path.home() / ".platformio" / "packages" / "framework-arduinoespressif32-libs" / "esp32s3" / "esp_sr" / "srmodels.bin"


def num(x, dec=0):
    s = f"{x:,.{dec}f}"
    return s.replace(",", " ").replace(".", ",").replace(" ", " ").replace("-", "−")


def pct(x, dec=1):
    return f"{num(100 * x, dec)} %"


def kib(b, dec=1):
    return f"{num(b / 1024, dec)} KB"


r = {}
g = json.loads((MOD / "gestos.json").read_text(encoding="utf-8"))
v = json.loads((MOD / "vibraciones.json").read_text(encoding="utf-8"))
rg, rv = int8.Red(MOD / "gestos.npz"), int8.Red(MOD / "vibraciones.npz")

# ------------------------------------------------------------------ gestos
fs, n, paso = datos.FS_GESTOS, datos.MUESTRAS_GESTO, 16
r["fs_gestos"] = f"{num(fs)} Hz"
r["ventana_s"] = f"{num(n / fs, 2)} s"
r["paso_s"] = f"{num(paso / fs, 2)} s"
r["inferencias_s"] = f"≈ {num(fs / paso, 1)}"
r["nyquist_gestos"] = f"{num(fs / 2)} Hz"
r["entradas_gestos"] = num(n * 6)
r["veces_vista"] = num(n // paso)
r["cola_bytes"] = f"{num(n * 6 * 4)} B"
c = rg.capas
for nombre, k in (("conv1", 0), ("conv2", 2), ("densa1", 5), ("densa2", 6)):
    cc = c[k]
    r[f"gestos_{nombre}_param"] = num(cc["pesos"].size + cc["sesgos"].size)
r["gestos_param"] = num(rg.parametros())
r["gestos_macs"] = num(rg.macs())
r["gestos_bytes"] = f"{num(g['bytes_tflite'])} B"
r["gestos_flatten"] = num(c[5]["ec"])
t = rg.tamanos()
r["gestos_vivos"] = f"{num(max(t[i] + t[i + 1] for i in range(len(t) - 1)))} B"
r["gestos_prec_float"] = pct(g["precision_float"])
r["gestos_prec_int8"] = pct(g["precision_int8"])
r["gestos_n_entreno"] = num(g["n_entreno"])
r["gestos_n_prueba"] = num(g["n_prueba"])
r["gestos_epocas"] = num(len(g["historia"]["loss"]))
m = np.array(g["confusion"])
r["gestos_errores"] = num(m.sum() - np.trace(m))
r["gestos_esc_ent"] = f"≈ {num(rg.esc_ent, 4)}"
r["gestos_cero_ent"] = num(rg.cero_ent)
r["gestos_rango_ent"] = (f"de {num((-128 - rg.cero_ent) * rg.esc_ent, 2)} a "
                         f"{num((127 - rg.cero_ent) * rg.esc_ent, 2)}")
r["gestos_paso_acel"] = f"≈ {num(rg.esc_ent * datos.ESCALA_ACEL * 1000, 0)} mg"
r["gestos_paso_giro"] = f"≈ {num(rg.esc_ent * datos.ESCALA_GIRO, 1)} °/s"
r["gestos_coinciden"] = f"{g['coinciden_int8py']} de {g['n_ref']}"
r["gestos_optim"] = num(g["tflite_optimizado"]["vectores_distintos"])
# coste comparado con el plazo: estimación con el ritmo publicado de
# person_detection en el ESP32 con ESP-NN (≈ 7,16 M MAC en 380 ms)
persona = json.loads((MOD / "persona_resumen.json").read_text(encoding="utf-8"))
ritmo_esp32 = persona["macs"] / 0.380
r["gestos_est_esp32"] = f"≈ {num(rg.macs() / ritmo_esp32 * 1e3, 1)} ms"
r["gestos_carga"] = pct(rg.macs() / ritmo_esp32 / (paso / fs), 2)

# energía: hipótesis de 0,12 W con la CPU trabajando (SUPUESTA)
P_ACTIVA = 0.12
t_inf = rg.macs() / ritmo_esp32
r["p_activa"] = f"{num(P_ACTIVA, 2)} W"
r["e_inferencia"] = f"≈ {num(P_ACTIVA * t_inf * 1e3, 2)} mJ"
r["p_red"] = f"≈ {num(P_ACTIVA * t_inf * fs / paso * 1e3, 2)} mW"

# ------------------------------------------------------------- vibraciones
fv, nv = datos.FS_VIB, datos.MUESTRAS_VIB
r["fs_vib"] = f"{num(fv)} Hz"
r["vib_ventana_ms"] = f"{num(nv / fv * 1000)} ms"
r["vib_casilla"] = f"≈ {num(fv / nv, 2)} Hz"
r["vib_banda"] = f"≈ {num(4 * fv / nv, 1)} Hz"
r["vib_techo"] = f"{num(datos.BANDAS * 4 * fv / nv)} Hz"
r["vib_ventanas_hora"] = num(3600 / (nv / fv))
r["vib_f0"] = f"de {num(47.5, 1)} a {num(49.5, 1)} Hz"
r["vib_bpfo"] = f"≈ {num(3.58 * 48.5, 0)} Hz"
r["vib_param"] = num(rv.parametros())
r["vib_macs"] = num(rv.macs())
r["vib_bytes"] = f"{num(v['bytes_tflite'])} B"
r["vib_umbral"] = f"≈ {num(v['umbral'], 2)}"
r["vib_umbral_rms"] = f"≈ {num(v['umbral_rms'] * 1000, 1)} mg"
r["vib_falsas"] = pct(v["falsas_alarmas"])
r["vib_falsas_rms"] = pct(v["falsas_alarmas_rms"])
p3 = v["falsas_alarmas"] ** 3
r["vib_p3"] = f"≈ {num(p3 * 1e7, 1)} · 10⁻⁷"
horas = 1 / (p3 * 3600 / (nv / fv))
r["vib_horas_falsa"] = f"≈ {num(float(f'{horas:.2g}'))} h"
r["vib_dias_falsa"] = f"≈ {num(horas / 24, 0)} días"
for averia, d in v["deteccion"].items():
    r[f"vib_{averia}_ae"] = pct(d["autocodificador"], 0)
    r[f"vib_{averia}_rms"] = pct(d["valor_eficaz"], 0)
    r[f"vib_{averia}_total"] = pct(d["cualquiera"], 0)
r["vib_n_entreno"] = num(v["n_entreno"])
r["vib_n_averia"] = num(v["n_averia"])
r["vib_perdida_final"] = num(v["historia"]["val_loss"][-1], 2)
r["vib_cola"] = f"{num(2 * nv * 4)} B"

# ------------------------------------------------------------ palabra clave
r["sr_bits_s"] = f"{num(16000 * 16 / 1000)} kbit/s"
r["sr_bloque_30ms"] = num(16000 * 0.030)
r["sr_modelos"] = f"≈ {num(SR.stat().st_size / 1024 ** 2, 2)} MB"
r["sr_particion"] = f"≈ {num(0x3E0000 / 1024 ** 2, 2)} MB"
r["ms_rasgos"] = num(49 * 40)

r["giro_min"] = f"≈ {num(np.degrees(0.6), 0)}°"
r["giro_max"] = f"≈ {num(np.degrees(1.7), 0)}°"

# ---------------------------------------------------------- ejercicios
for nombre, p_ in (("16", 16), ("8", 8)):
    r[f"e1_inf_{nombre}"] = f"≈ {num(fs / p_, 2)}"
    r[f"e1_lat_{nombre}"] = f"≈ {num(p_ / fs * 1000 + 3, 0)} ms"
    r[f"e1_veces_{nombre}"] = num(n // p_)
r["e2_alias20"] = f"{num(abs(35 - 2 * 20))} Hz"
r["e2_alias50"] = f"{num(abs(35 - 50))} Hz"
for nombre, val in (("1g", 1 / 2), ("4g", 4 / 2), ("giro", -300 / 500)):
    q = int(rg.cuantizar([val])[0])
    r[f"e4_q_{nombre}"] = num(q)
    r[f"e4_r_{nombre}"] = num((q - rg.cero_ent) * rg.esc_ent, 3)
k_giro = int(48.3 / (fv / nv))
r["e5_casilla_giro"] = num(round(48.3 / (fv / nv), 2), 2)
r["e5_k_giro"] = num(round(48.3 / (fv / nv)))
bpfo = 3.58 * 48.3
r["e5_bpfo"] = f"≈ {num(bpfo, 1)} Hz"
r["e5_k_bpfo"] = num(round(bpfo / (fv / nv)))
for nombre, f_ in (("giro", 48.3), ("bpfo", bpfo)):
    k = round(f_ / (fv / nv))
    b = (k - 1) // 4
    r[f"e5_banda_{nombre}"] = num(b)
    r[f"e5_lim_{nombre}"] = (f"casillas {4 * b + 1} a {4 * b + 4}, de "
                            f"{num((4 * b + 0.5) * fv / nv, 1)} a "
                            f"{num((4 * b + 4.5) * fv / nv, 1)} Hz")
p5 = v["falsas_alarmas"] ** 5
r["e6_p5"] = f"≈ {num(p5 * 1e12, 1)} · 10⁻¹²"
h5 = 1 / (p5 * 3600 / (nv / fv))
r["e6_horas5"] = f"≈ {num(h5 / 24 / 365, 0)} años"
r["e6_retraso3"] = f"{num(3 * nv / fv * 1000)} ms"
r["e6_retraso5"] = f"{num(5 * nv / fv * 1000)} ms"
r["e11_ventanas_400"] = f"≈ {num(0.400 / (paso / fs), 2)}"
r["e11_lat_cola10"] = f"{num(10 * 0.400, 1)} s"

# ------------------------------------------------------ memoria al compilar
ev = json.loads(EVID.read_text(encoding="utf-8"))["resultados"]
med = {(x["proyecto"], x["entorno"]): x for x in ev if x.get("ok")}
for proy, env, clave in (("69a-captura-imu", "esp32", "a_esp32"), ("69b-gestos-imu", "esp32", "b_esp32"),
                         ("69b-gestos-imu", "esp32c3", "b_c3"), ("69c-vibraciones-anomalias", "esp32", "c_esp32"),
                         ("69d-palabra-clave", "esp32s3", "d_s3")):
    x = med[(proy, env)]
    r[f"ram_{clave}"] = kib(x["ram"][0])
    r[f"flash_{clave}"] = kib(x["flash"][0], 0)
r["ram_red_gestos"] = kib(med[("69b-gestos-imu", "esp32")]["ram"][0] - med[("69a-captura-imu", "esp32")]["ram"][0])

print(json.dumps(r, ensure_ascii=False))
