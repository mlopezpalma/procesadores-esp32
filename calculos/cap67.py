"""Capítulo 67 — Visión artificial clásica: cuentas del texto.

Operaciones por píxel: contadas a mano en vision.h (lecturas,
sumas/restas, desplazamientos, comparaciones, divisiones y escrituras)
y repetidas en la tabla del texto. Cota inferior del tiempo: una
operación por ciclo a 240 MHz (variantes.json), sin esperas de memoria.
Hipótesis (se dicen en el texto): ruido del sensor σ = 4 niveles de
gris; PSRAM a 40 MB/s (ESP32) y 80 MB/s (S3, octal sin DTR).
Lo que no es hipótesis sale del código: el umbral de Otsu de
bimodal.pgm, las manchas de formas.pgm y la versión del QR de prueba.
"""
import json
import math
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO / "python"))
from vision import algoritmos as A, pgm  # noqa: E402
from vision import generar_imagenes as G  # noqa: E402

R = {}
F_CPU = 240e6


def coma(x, dec=1):
    t = f"{x:,.{dec}f}".replace(",", " ").replace(".", ",")
    return t if abs(x) >= 10000 else t.replace(" ", "")


def sci(x, dec=1):
    """1,5 · 10¹² con exponente en superíndice Unicode."""
    e = math.floor(math.log10(abs(x)))
    sup = str(e).translate(str.maketrans("-0123456789", "⁻⁰¹²³⁴⁵⁶⁷⁸⁹"))
    return f"{coma(x / 10 ** e, dec)} · 10{sup}"


def ms(s):
    return f"≈ {coma(s * 1e3, 2)} ms" if s < 0.01 else f"≈ {coma(s * 1e3, 1)} ms"


QVGA, QQVGA = 320 * 240, 160 * 120
R["qvga"], R["qqvga"] = coma(QVGA, 0), coma(QQVGA, 0)

OPS = {"histograma": 4, "umbral": 3, "media": 20, "sobel": 25,
       "diferencia": 7, "manchas": 6, "color": 30}
for k, v in OPS.items():
    R[f"ops_{k}"] = str(v)
    R[f"t_{k}_qvga"] = ms(v * QVGA / F_CPU)
    R[f"t_{k}_qqvga"] = ms(v * QQVGA / F_CPU)
    R[f"mops_{k}_qvga"] = coma(v * QVGA / 1e6, 2)
R["otsu_ops"] = coma(255 * 10, 0)
R["t_otsu"] = f"≈ {coma(255 * 10 / F_CPU * 1e6, 0)} µs"

# Cadenas de cada proyecto
t67a = (OPS["histograma"] + OPS["umbral"]) * QVGA / F_CPU
t67b = (OPS["media"] + OPS["sobel"]) * QVGA / F_CPU
t67c = (OPS["diferencia"] + OPS["manchas"]) * QQVGA / F_CPU
t67d = (OPS["color"] + OPS["manchas"]) * QQVGA / F_CPU
t67e = (OPS["histograma"] * QQVGA + 3 * 60 * 160) / F_CPU
for k, v in (("67a", t67a), ("67b", t67b), ("67c", t67c), ("67d", t67d),
             ("67e", t67e)):
    R[f"t_{k}"] = ms(v)
    R[f"fps_{k}"] = f"≈ {coma(1 / v, 0)} fps"

# Memoria movida frente a la PSRAM: Sobel lee y escribe 1 byte por píxel
for chip, bw in (("esp32", 40e6), ("s3", 80e6)):
    R[f"t_mem_sobel_{chip}"] = ms(2 * QVGA / bw)
R["etiquetas_qvga"] = f"{coma(2 * QVGA / 1e3, 1)} kB"
R["etiquetas_qqvga"] = f"{coma(2 * QQVGA / 1e3, 1)} kB"
# quirc con QUIRC_MAX_REGIONS = 254: las etiquetas (8 bits) se escriben
# sobre la copia de la imagen (QUIRC_PIXEL_ALIAS_IMAGE), 1 byte/píxel
R["quirc_mem"] = f"{coma(QVGA / 1e3, 1)} kB"

# Otsu en la imagen de prueba
bim = pgm.leer(REPO / "python/vision/imagenes/bimodal.pgm")
h = A.histograma(bim)
t = A.umbral_otsu(h)
R["otsu_bimodal"] = str(t)
k = range(256)
m0 = sum(i * h[i] for i in k if i <= t) / h[:t + 1].sum()
m1 = sum(i * h[i] for i in k if i > t) / h[t + 1:].sum()
R["otsu_m0"], R["otsu_m1"] = coma(m0, 1), coma(m1, 1)
R["otsu_medio"] = coma((m0 + m1) / 2, 1)
d_max = 255.0 * QVGA ** 2          # |N·S0 - w0·ST| <= 255·N²
R["otsu_d_max"] = "≈ " + sci(d_max)
R["otsu_d2_max"] = "≈ " + sci(d_max ** 2)
R["dos_64"] = "≈ " + sci(2.0 ** 64)

# Manchas de formas.pgm (umbral 100)
mf = A.manchas(A.umbralizar(pgm.leer(REPO / "python/vision/imagenes/formas.pgm"), 100))
R["formas_n"] = str(len(mf))
rect = [m for m in mf if (m.xmin, m.ymin) == (12, 14)][0]
R["rect_area"] = coma(rect.area, 0)
R["rect_cx"], R["rect_cy"] = (coma(c, 1) for c in rect.centroide)

# Falsas alarmas por ruido en la diferencia (67c)
sigma, umbral = 4.0, 25
sd = sigma * math.sqrt(2)
p = math.erfc(umbral / (sd * math.sqrt(2)))
R["ruido_sigma_d"] = coma(sd, 1)
R["ruido_z"] = coma(umbral / sd, 1)
R["ruido_p"] = "≈ " + sci(p)
R["ruido_px"] = f"≈ {coma(p * QQVGA, 2)}"
p10 = math.erfc(10 / (sd * math.sqrt(2)))
R["ruido_px_u10"] = f"≈ {coma(p10 * QQVGA, 0)}"

# Servo (67d): 50 Hz y 14 bits
paso_us = 20e3 / 2 ** 14
R["servo_paso_us"] = f"≈ {coma(paso_us, 2)} µs"
R["servo_paso_grados"] = f"≈ {coma(paso_us / 2000 * 180, 2)}°"

# Seguidor de línea (67e)
R["linea_resolucion"] = f"≈ {coma(2 / 159, 4)}"
R["linea_banda"] = str(60 // 3)

# QR de prueba
import segno  # noqa: E402
qr = segno.make(G.URL_QR, error="m")
R["qr_version"] = str(qr.version)
R["qr_modulos"] = str(17 + 4 * qr.version)
R["qr_lado_px"] = str((17 + 4 * qr.version) * 4)

# --- Ejercicios -------------------------------------------------------------
import numpy as np  # noqa: E402
parche = np.array([[10, 10, 80], [10, 10, 80], [10, 10, 80]], np.uint8)
gx = int((A.NUCLEO_GX * parche).sum())
gy = int((A.NUCLEO_GY * parche).sum())
R["e4_gx"], R["e4_gy"] = str(gx), str(gy)
R["e4_g"] = str(min(abs(gx) + abs(gy), 255))
R["e4_g_sin"] = str(abs(gx) + abs(gy))
parche2 = np.array([[10, 10, 10], [10, 10, 80], [10, 80, 80]], np.uint8)
gx2 = int((A.NUCLEO_GX * parche2).sum())
gy2 = int((A.NUCLEO_GY * parche2).sum())
R["e4_gx2"], R["e4_gy2"] = str(gx2), str(gy2)
R["e4_g2"] = str(min(abs(gx2) + abs(gy2), 255))
R["e5_sigma"] = coma(20 / 3, 1)
R["e5_snr"] = coma(3, 0)
h, sat, v = A.a_hsv(np.array([[[200, 60, 50]]], np.uint8))
R["e9_h"], R["e9_s"], R["e9_v"] = str(int(h[0, 0])), str(int(sat[0, 0])), str(int(v[0, 0]))
cx = (160 - 1) / 2 + 30
e = (2 * cx - 159) / 159
R["e10_cx"] = coma(cx, 1)
R["e10_e"] = coma(e, 3)
R["e10_giro"] = coma(0.6 * e, 3)
R["e10_izq"] = coma(0.45 + 0.6 * e, 3)
R["e10_der"] = coma(0.45 - 0.6 * e, 3)
w0 = w1 = 0.5
R["e2_var"] = coma(w0 * w1 * (50 - 150) ** 2, 0)
dos = np.array([[50] * 4 + [150] * 4], np.uint8)
R["e2_t"] = str(A.umbral_otsu(A.histograma(dos)))
sys.path.insert(0, str(REPO / "soluciones" / "67-e7-morfologia"))
import morfologia as M  # noqa: E402
m75 = A.umbralizar(pgm.leer(REPO / "python/vision/imagenes/ruido.pgm"), 75)
R["e7_antes"] = str(len(A.manchas(m75)))
R["e7_despues"] = str(len(A.manchas(M.apertura(m75))))
m8 = np.array([[1, 1, 0, 0, 1, 0], [0, 1, 0, 1, 1, 0],
               [0, 1, 1, 0, 0, 0], [1, 0, 1, 1, 0, 1]], np.uint8) * 255
l4 = A.manchas(m8)
R["e8_n4"] = str(len(l4))
from scipy import ndimage  # noqa: E402
R["e8_n8"] = str(ndimage.label(m8 > 0, structure=np.ones((3, 3)))[1])
mayor = max(l4, key=lambda m: m.area)
R["e8_area"] = str(mayor.area)
R["e8_cx"], R["e8_cy"] = (coma(c, 2) for c in mayor.centroide)
h2, s2, v2 = A.a_hsv(np.array([[[100, 30, 25]]], np.uint8))
R["e9_h2"], R["e9_s2"], R["e9_v2"] = str(int(h2[0, 0])), str(int(s2[0, 0])), str(int(v2[0, 0]))
R["e11_qqvga"] = ms(60e-3 / 4)
R["e11_obj"] = ms(1 / 15)
R["e11_ciclos"] = coma(60 / (t67b * 1e3), 1)
m_max = 240 // 3 - 8
R["e12_modulos"] = str(m_max)
R["e12_version"] = str((m_max - 17) // 4)
R["e12_lado"] = str((17 + 4 * ((m_max - 17) // 4) + 8) * 3)

print(json.dumps(R, ensure_ascii=False, indent=1))
