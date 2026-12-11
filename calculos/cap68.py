"""Capítulo 68 — Visión con redes neuronales.

Imprime un único JSON {clave: texto ya formateado} que el capítulo
cita con {=cap68.clave}.

Fuentes de los datos:
- Modelos propios: python/tinyml/modelos/*.json, *.npz y *.tflite,
  que escribe tinyml.entrenar (datos SINTÉTICOS, semilla fija).
- Modelo person_detection: modelos/persona_resumen.json, que escribe
  tinyml.resumen_tflite a partir de person_detect_model_data.cc
  (esp-tflite-micro, Apache 2.0).
- Latencias publicadas de person_detection, función invoke(), con y
  sin ESP-NN: README de github.com/espressif/esp-tflite-micro
  (S3 54 / 2300 ms a 240 MHz; ESP32 380 / 4084 ms a 240 MHz;
  C3 426 / 3355 ms a 160 MHz).
- Latencias publicadas de ESP-DL en el S3: README de los componentes
  human_face_detect 0.5.3 y human_face_recognition 0.3.4.
- Memoria medida al compilar: evidencia-compilacion.json, que escribe
  simulador/caso021_compilar.py.
- YOLOX de OpenCV Zoo: entrada 640×640, pasos 8, 16 y 32 (yolox.py).
"""
import json
import sys
from pathlib import Path

AQUI = Path(__file__).resolve().parent
REPO = AQUI.parent
sys.path.insert(0, str(REPO / "python"))
from tinyml import int8  # noqa: E402

MOD = REPO / "python" / "tinyml" / "modelos"
EVID = REPO.parent / "evidencia-compilacion.json"


def num(x, dec=0):
    s = f"{x:,.{dec}f}"
    return s.replace(",", " ").replace(".", ",").replace(" ", "\u202f").replace("-", "\u2212")


def pct(x, dec=1):
    return f"{num(100 * x, dec)} %"


def kib(b, dec=1):
    return f"{num(b / 1024, dec)} KB"


r = {}
info = {n: json.loads((MOD / f"{n}.json").read_text(encoding="utf-8"))
        for n in ("formas", "objetos", "gestos", "vibraciones")}
red = {n: int8.Red(MOD / f"{n}.npz") for n in info}
persona = json.loads((MOD / "persona_resumen.json").read_text(encoding="utf-8"))

# ---------------------------------------------------------- formas, capa a capa
f, rf = info["formas"], red["formas"]
capas = [c for c in rf.capas]
conv1, conv2, densa = capas[0], capas[2], capas[5]


def params(c):
    return c["pesos"].size + c["sesgos"].size


def macs(c):
    if c["tipo"] == int8.CONV:
        return c["sh"] * c["sw"] * c["sc"] * c["kh"] * c["kw"] * c["ec"]
    return c["pesos"].size


for nombre, c in (("conv1", conv1), ("conv2", conv2), ("densa", densa)):
    r[f"formas_{nombre}_param"] = num(params(c))
    r[f"formas_{nombre}_macs"] = num(macs(c))
r["formas_param"] = num(rf.parametros())
r["formas_macs"] = num(rf.macs())
r["formas_bytes"] = f"{num(f['bytes_tflite'])} B"
r["formas_bytes_float"] = f"≈ {kib(4 * rf.parametros())}"
r["formas_bytes_int8"] = f"≈ {kib(sum(c['pesos'].size + 4 * c['sesgos'].size for c in capas if c['pesos'] is not None))}"
t = rf.tamanos()
r["formas_tensores"] = " → ".join(f"{num(v)}" for v in t) + " B"
vivos = max(t[i] + t[i + 1] for i in range(len(t) - 1))
r["formas_vivos"] = f"{num(vivos)} B"
r["formas_trabajo"] = f"{num(2 * max(t[1:]))} B"
r["formas_conv1_salida"] = f"{num(t[1])} B"
r["formas_entrada"] = f"{num(t[0])} B"
r["formas_flatten"] = num(conv2["sh"] // 2 * conv2["sw"] // 2 * conv2["sc"])
r["formas_prec_float"] = pct(f["precision_float"])
r["formas_prec_int8"] = pct(f["precision_int8"])
r["formas_n_entreno"] = num(f["n_entreno"])
r["formas_n_valid"] = num(f["n_valid"])
r["formas_n_prueba"] = num(f["n_prueba"])
r["formas_epocas"] = num(len(f["historia"]["loss"]))
r["formas_val_final"] = pct(f["historia"]["val_accuracy"][-1])
r["formas_ent_final"] = pct(f["historia"]["accuracy"][-1])
m = f["confusion"]
r["formas_cuadrado_circulo"] = num(m[2][1])
r["formas_cuadrados"] = num(sum(m[2]))
r["formas_nada_ok"] = f"{num(m[0][0])} de {num(sum(m[0]))}"
r["coinciden"] = f"{f['coinciden_int8py']} de {f['n_ref']}"
r["optim_distintos"] = num(f["tflite_optimizado"]["vectores_distintos"])
r["optim_dif"] = num(f["tflite_optimizado"]["dif_max"])
r["objetos_optim_distintos"] = num(info["objetos"]["tflite_optimizado"]["vectores_distintos"])
r["objetos_optim_dif"] = num(info["objetos"]["tflite_optimizado"]["dif_max"])

# ---------------------------------------------------------- cuantización
r["esc_ent"] = f"≈ {num(rf.esc_ent, 5)}"
r["esc_ent_inv"] = f"{num(1 / rf.esc_ent, 0)}"
r["cero_ent"] = num(rf.cero_ent)
r["err_ent"] = f"≈ {num(rf.esc_ent / 2, 5)}"
r["esc_sal"] = f"≈ {num(rf.esc_sal, 3)}"
r["cero_sal"] = num(rf.cero_sal)
r["rango_sal"] = (f"de {num((-128 - rf.cero_sal) * rf.esc_sal, 1)} a "
                  f"{num((127 - rf.cero_sal) * rf.esc_sal, 1)}")
mult, desp = int(conv1["mult"][0]), int(conv1["desp"][0])
M = mult * 2.0 ** (desp - 31)
r["m_conv1"] = f"≈ {num(M, 5)}"
r["mult_conv1"] = num(mult)
r["desp_conv1"] = num(desp)
r["m_conv1_canales"] = num(conv1["mult"].size)
r["act_min_conv1"] = num(conv1["act_min"])
r["sesgo_conv1"] = num(int(conv1["sesgos"][0]))
# ejemplo: 0,3 con escala 1/255 y cero −128
q = int(rf.cuantizar([0.3])[0])
r["q_ejemplo"] = num(q)
r["deq_ejemplo"] = num((q - rf.cero_ent) * rf.esc_ent, 5)

# ---------------------------------------------------------- person_detection
mp = persona["macs"]
r["persona_bytes"] = f"{num(persona['bytes'])} B"
r["persona_kb"] = f"≈ {kib(persona['bytes'], 0)}"
r["persona_pesos"] = f"{num(persona['bytes_pesos'])} B"
r["persona_macs"] = f"≈ {num(mp / 1e6, 2)} millones"
r["persona_capas"] = num(persona["operaciones"]["CONV_2D"] + persona["operaciones"]["DEPTHWISE_CONV_2D"])
publicadas = {"s3": (54, 2300, 240), "esp32": (380, 4084, 240), "c3": (426, 3355, 160)}
for chip, (con, sin, mhz) in publicadas.items():
    r[f"persona_mmacs_{chip}"] = f"≈ {num(mp / (con * 1e-3) / 1e6, 0)} millones de MAC/s"
    r[f"persona_ciclo_{chip}"] = f"≈ {num(mp / (con * 1e-3) / (mhz * 1e6), 2)}"
    r[f"persona_ciclo_sin_{chip}"] = f"≈ {num(mp / (sin * 1e-3) / (mhz * 1e6), 3)}"
    r[f"persona_mejora_{chip}"] = f"≈ {num(sin / con, 0)} veces"
# estimaciones para los modelos propios con el ritmo publicado (hipótesis)
for nombre in ("formas", "objetos"):
    for chip, (con, _, _) in (("s3", publicadas["s3"]), ("esp32", publicadas["esp32"])):
        ritmo = mp / (con * 1e-3)
        r[f"est_{nombre}_{chip}"] = f"≈ {num(red[nombre].macs() / ritmo * 1e3, 1)} ms"
r["persona_entrada"] = f"{persona['entrada'][1]} × {persona['entrada'][2]}"
r["persona_vivos"] = f"{num(persona['vivos'])} B"
r["persona_arena_ejemplo"] = f"{num(100 + 60)} KB"

# ---------------------------------------------------------- FOMO (objetos)
o, ro = info["objetos"], red["objetos"]
r["objetos_param"] = num(ro.parametros())
r["objetos_macs"] = f"≈ {num(ro.macs() / 1e6, 2)} millones"
r["objetos_bytes"] = f"{num(o['bytes_tflite'])} B"
to = ro.tamanos()
r["objetos_vivos"] = f"{num(max(to[i] + to[i + 1] for i in range(len(to) - 1)))} B"
r["objetos_salida"] = f"{num(to[-1])} valores"
for k in ("float", "int8"):
    d = o["deteccion"][k]
    r[f"objetos_prec_{k}"] = pct(d["precision"])
    r[f"objetos_exh_{k}"] = pct(d["exhaustividad"])
    r[f"objetos_f1_{k}"] = num(d["f1"], 3)
    r[f"objetos_vp_{k}"] = num(d["vp"])
    r[f"objetos_fp_{k}"] = num(d["fp"])
    r[f"objetos_fn_{k}"] = num(d["fn"])
r["objetos_total"] = num(o["objetos_prueba"])
r["objetos_imagenes"] = num(o["n_prueba"])
r["objetos_peso"] = num(o["peso_objeto"])
r["objetos_celdas"] = num(12 * 12)
r["objetos_fondo"] = pct(1 - o["objetos_prueba"] / (o["n_prueba"] * 144))

# ---------------------------------------------------------- caras (ESP-DL)
caras = REPO / "proyectos" / "68c-caras-espdl" / "data" / "modelos"
tam = {p.stem: p.stat().st_size for p in caras.glob("*.espdl")}
r["caras_msr"] = kib(tam["human_face_detect_msr_s8_v1"], 0)
r["caras_mnp"] = kib(tam["human_face_detect_mnp_s8_v1"], 0)
r["caras_mfn"] = f"{num(tam['human_face_feat_mfn_s8_v1'] / 1024 ** 2, 2)} MB"
r["caras_total"] = f"{num(sum(tam.values()) / 1024 ** 2, 2)} MB"
r["caras_littlefs"] = f"{num(0x4E0000 / 1024 ** 2, 2)} MB"
r["caras_app"] = f"{num(0x300000 / 1024 ** 2, 0)} MB"
r["caras_qvga_rgb565"] = f"{num(320 * 240 * 2)} B"

# ---------------------------------------------------------- reparto con el PC
r["vga_rgb565"] = f"{num(640 * 480 * 2)} B"
r["gris96"] = f"{num(96 * 96)} B"
r["yolox_candidatos"] = num(sum((640 // s) ** 2 for s in (8, 16, 32)))
r["yolox_blob"] = f"≈ {num(640 * 640 * 3 * 4 / 1024 ** 2, 1)} MB"

# ---------------------------------------------------------- memoria medida al compilar
ev = json.loads(EVID.read_text(encoding="utf-8"))["resultados"]
med = {(x["proyecto"], x["entorno"]): x for x in ev if x.get("ok")}
for proy, env, clave in (("68a-formas-int8", "esp32", "a_esp32"), ("68a-formas-int8", "esp32c3", "a_c3"),
                         ("68b-personas-tflm", "esp32s3", "b_s3"), ("68c-caras-espdl", "esp32s3", "c_s3"),
                         ("68d-fomo-objetos", "esp32s3", "d_s3"), ("68e-vision-pc", "esp32", "e_esp32"),
                         ("69a-captura-imu", "esp32", "base_esp32")):
    x = med[(proy, env)]
    r[f"ram_{clave}"] = kib(x["ram"][0])
    r[f"flash_{clave}"] = kib(x["flash"][0], 0)

# ---------------------------------------------------------- ejercicios
r["e1_param"] = num(9 * 8 * 16 + 16)
r["e1_macs1"] = num(24 * 24 * 16 * 9 * 8)
r["e1_macs2"] = num(12 * 12 * 16 * 9 * 8)
r["e2_param"] = num(8 * 8 * 16 * 4 + 4)
r["e2_flat64"] = num(16 * 16 * 16)
r["e2_param64"] = num(16 * 16 * 16 * 4 + 4)
for nombre, v in (("0", 0.0), ("05", 0.5), ("1", 1.0), ("12", 1.2)):
    q = int(rf.cuantizar([v])[0])
    d = (q - rf.cero_ent) * rf.esc_ent
    r[f"e3_q{nombre}"] = num(q)
    r[f"e3_r{nombre}"] = num(d, 5)
    r[f"e3_err{nombre}"] = num(abs(d - v), 5)
import numpy as _np
logq = _np.array([90, 40, 71, 60])
z = (logq - rf.cero_sal) * rf.esc_sal
pz = int8.softmax(z)
r["e4_logitos"] = ", ".join(num(v, 2) for v in z)
r["e4_prob"] = ", ".join(pct(v) for v in pz)
r["e4_clase"] = clases_f = f["clases"][int(pz.argmax())]
Me = 1518500250 * 2.0 ** (-6 - 31)
r["e5_m"] = f"≈ {num(Me, 6)}"
r["e5_prod"] = f"≈ {num(15000 * Me, 2)}"
ye = int(int8.mbqm(_np.array([15000]), 1518500250, -6)[0])
r["e5_mbqm"] = num(ye)
r["e5_y"] = num(min(127, max(-128, ye - 128)))
yn = int(int8.mbqm(_np.array([-15000]), 1518500250, -6)[0])
r["e5_mbqm_neg"] = num(yn)
r["e5_y_neg_sin"] = num(yn - 128)
for chip, (con, _, _) in publicadas.items():
    r[f"e6_fps_{chip}"] = f"≈ {num(1000 / con, 1)}"
r["e6_vistas_esp32"] = f"≈ {num(1000 / 380, 1)}"
r["e7_retraso"] = f"≈ {num(2 * 0.380, 2)} s"
for chip, ms in (("esp32", 380), ("s3", 54)):
    r[f"e10_j_{chip}"] = f"≈ {num(0.5 * ms / 1000, 3)} J"
r["e10_wh_placa"] = f"{num(0.5 * 8, 1)} Wh"
r["e10_wh_wifi"] = f"{num(0.8 * 8, 1)} Wh"
normal = 24 * 24 * 64 * 9 * 64
separable = 24 * 24 * 64 * 9 + 24 * 24 * 64 * 64
r["e11_normal"] = num(normal)
r["e11_sep"] = num(separable)
r["e11_veces"] = f"≈ {num(normal / separable, 1)}"

print(json.dumps(r, ensure_ascii=False))
