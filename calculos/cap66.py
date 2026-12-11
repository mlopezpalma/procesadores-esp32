"""Capítulo 66 — Cámaras en el ESP32: cuentas del texto.

Datos de fuentes (se citan en el texto):
  - OV2640, hoja de datos v1.6: tLINE = 1922 tP y 1248 líneas por
    fotograma en UXGA; tLINE = 1190 tP y 672 líneas en SVGA; 800 tP de
    datos por línea en SVGA; tP = 27,78 ns y PCLK de 36 MHz a 15 fps
    en UXGA; XVCLK de 6 a 24 MHz; píxel de 2,2 µm; 1632 x 1232 píxeles.
  - sdkconfig del núcleo 3.3.13: PSRAM a 80 MHz, cuádruple en ESP32 y
    octal en el S3; SCCB a 100 kHz.
  - Ai-Thinker ESP32-CAM, especificación v1.0: 6 mA a 5 V en deep sleep.
  - Seeed, XIAO ESP32S3 Sense: 14 µA en deep sleep; 0,24 A de media con
    el OV2640 en VGA.
Hipótesis (se dicen en el texto): PCLK = 20 MHz para el caso general;
40 kB por foto JPEG VGA; 2 s despierta por foto; batería de 2000 mAh.
"""
import json

R = {}


def coma(x, dec=1):
    t = f"{x:,.{dec}f}".replace(",", " ").replace(".", ",")
    return t if abs(x) >= 10000 else t.replace(" ", "")


def mb(b):           # bytes -> texto en kB o MB (base 1000)
    return f"{coma(b / 1e6, 2)} MB" if b >= 1e6 else f"{coma(b / 1e3, 1)} kB"


# --- Sensor -----------------------------------------------------------------
R["ov2640_pixeles"] = coma(1632 * 1232, 0)
R["ov2640_util"] = coma(1600 * 1200, 0)
lado_x, lado_y = 1600 * 2.2e-3, 1200 * 2.2e-3   # mm
R["ov2640_area"] = f"{coma(lado_x, 2)} × {coma(lado_y, 2)} mm"
R["ov2640_diag"] = f"≈ {coma((lado_x ** 2 + lado_y ** 2) ** .5, 1)} mm"

# --- Tiempos del DVP (hoja de datos del OV2640) ------------------------------
tp = 27.78e-9
R["pclk_tp"] = f"≈ {coma(1 / tp / 1e6, 1)} MHz"
pclk_uxga = 1922 * 1248 * 15
R["pclk_uxga"] = f"≈ {coma(pclk_uxga / 1e6, 2)} MHz"
pclk_svga = 1190 * 672 * 30
R["pclk_svga"] = f"≈ {coma(pclk_svga / 1e6, 2)} MHz"
R["tline_svga"] = f"≈ {coma(1190 / pclk_svga * 1e6, 1)} µs"
R["tframe_svga"] = f"≈ {coma(1190 * 672 / pclk_svga * 1e3, 1)} ms"
R["href_alto_svga"] = f"≈ {coma(800 / pclk_svga * 1e6, 1)} µs"
R["href_bajo_svga"] = f"≈ {coma(390 / pclk_svga * 1e6, 1)} µs"
R["vsync_svga"] = f"≈ {coma(4 * 1190 / pclk_svga * 1e6, 0)} µs"
eta = 800 * 600 / (1190 * 672)
R["eta_svga"] = f"≈ {coma(100 * eta, 0)} %"
R["eta_uxga"] = f"≈ {coma(100 * 1600 * 1200 / (1922 * 1248), 0)} %"

# --- Bytes por fotograma y caudal ---------------------------------------------
RES = {"qqvga": (160, 120), "qvga": (320, 240), "vga": (640, 480),
       "svga": (800, 600), "uxga": (1600, 1200)}
BPP = {"gris": 1, "rgb565": 2, "rgb888": 3}
for r, (w, h) in RES.items():
    R[f"px_{r}"] = coma(w * h, 0)
    for f, b in BPP.items():
        R[f"b_{r}_{f}"] = mb(w * h * b)
# En el bus: el OV2640 envía 2 bytes por píxel en YUV/RGB565 y también
# en «escala de grises» (el ESP32 se queda con Y): ll_cam.c del driver.
caudal_vga = 640 * 480 * 2 * 30
R["caudal_vga30"] = mb(caudal_vga) + "/s"
R["caudal_qvga30"] = mb(320 * 240 * 2 * 30) + "/s"
R["pclk_min_vga30"] = f"≈ {coma(caudal_vga / eta / 1e6, 1)} MHz"
PCLK = 20e6
for r in ("qvga", "vga", "svga"):
    w, h = RES[r]
    R[f"fps_max_{r}"] = f"≈ {coma(PCLK * eta / (w * h * 2), 0)} fps"
R["caudal_bus_20"] = f"{coma(PCLK / 1e6, 0)} MB/s"

# --- PSRAM --------------------------------------------------------------------
psram32 = 4 * 80e6 / 8
psram_s3 = 8 * 80e6 / 8
R["psram_esp32"] = f"{coma(psram32 / 1e6, 0)} MB/s"
R["psram_s3"] = f"{coma(psram_s3 / 1e6, 0)} MB/s"
R["psram_s3_dtr"] = f"{coma(2 * psram_s3 / 1e6, 0)} MB/s"
R["psram_uso_vga30"] = f"≈ {coma(100 * caudal_vga / psram32, 0)} %"
R["uxga_rgb_bufs_4mb"] = coma(4 * 1024 * 1024 // (1600 * 1200 * 2), 0)
R["uxga_rgb_bufs_8mb"] = coma(8 * 1024 * 1024 // (1600 * 1200 * 2), 0)

# --- SCCB -----------------------------------------------------------------------
bits = 2 + 3 * 9          # inicio, parada y 3 bytes de 9 bits (con ACK/X)
R["sccb_bits"] = str(bits)
R["sccb_reg"] = f"≈ {coma(bits / 100e3 * 1e3, 2)} ms"
R["sccb_200"] = f"≈ {coma(200 * bits / 100e3 * 1e3, 0)} ms"

# --- JPEG, red y tarjeta (hipótesis: 40 kB por foto VGA) --------------------------
FOTO = 40e3
R["foto_kb"] = mb(FOTO)
R["compresion_vga"] = f"≈ {coma(640 * 480 * 2 / FOTO, 0)}"
R["stream_10fps"] = f"{mb(10 * FOTO)}/s"
R["stream_10fps_mbit"] = f"{coma(10 * FOTO * 8 / 1e6, 1)} Mbit/s"
fotos_dia = 24 * 60
R["lapso_dia"] = coma(fotos_dia, 0)
R["lapso_mb_dia"] = mb(fotos_dia * FOTO)
R["lapso_dias_32gb"] = f"≈ {coma(32e9 / (fotos_dia * FOTO), 0)} días"
R["lapso_video_s"] = f"{coma(fotos_dia / 24, 0)} s"
R["mqtt_tramas"] = f"≈ {coma(FOTO / 1440, 0)}"

# --- Batería (66e) ---------------------------------------------------------------
BAT = 2000.0                      # mAh
cam_sleep = 6.0                   # mA a 5 V (Ai-Thinker)
xiao_sleep = 0.014                # mA (Seeed)
R["bat_cam_horas"] = f"≈ {coma(BAT / cam_sleep, 0)} h"
R["bat_cam_dias"] = f"≈ {coma(BAT / cam_sleep / 24, 0)} días"
R["bat_xiao_anios"] = f"≈ {coma(BAT / xiao_sleep / 24 / 365, 0)} años"
foto_mah = 240 * 2 / 3600         # 0,24 A durante 2 s
R["foto_mah"] = f"≈ {coma(foto_mah, 2)} mAh"
dia_xiao = 10 * foto_mah + xiao_sleep * 24
R["dia_xiao_10"] = f"≈ {coma(dia_xiao, 2)} mAh"
R["bat_xiao_10_dias"] = f"≈ {coma(BAT / dia_xiao, 0)} días"
R["sleep_xiao_dia"] = f"≈ {coma(xiao_sleep * 24, 2)} mAh"
R["fotos_mitad"] = f"≈ {coma(xiao_sleep * 24 / foto_mah, 1)}"

# --- Ejercicios -------------------------------------------------------------------
xga = 1024 * 768 * 2
libre = 4 * 1024 * 1024 - 300 * 1024
R["e1_bytes"] = coma(xga, 0) + " B"
R["e1_libre"] = coma(libre, 0) + " B"
R["e1_caben"] = str(libre // xga)
R["e1_cociente"] = coma(libre / xga, 2)
pclk_cif = 595 * 336 * 60
R["e2_pclk"] = f"≈ {coma(pclk_cif / 1e6, 2)} MHz"
R["e2_tline"] = f"≈ {coma(595 / pclk_cif * 1e6, 1)} µs"
R["e2_eta"] = f"≈ {coma(100 * 400 * 296 / (595 * 336), 0)} %"
t24 = 1 / 24e6
R["e3_periodo"] = f"≈ {coma(t24 * 1e9, 1)} ns"
R["e3_medio"] = f"≈ {coma(t24 / 2 * 1e9, 1)} ns"
R["e3_estable"] = f"≈ {coma(t24 / 2 * 1e9 - 5, 1)} ns"
R["e3_margen"] = f"≈ {coma(t24 / 2 * 1e9 - 5 - 15, 1)} ns"
lect = 600 * 1190 / pclk_svga
R["e5_lectura"] = f"≈ {coma(lect * 1e3, 1)} ms"
R["e5_vueltas"] = coma(1200 / 60 * lect, 2)
R["e5_grados"] = f"≈ {coma(360 * 1200 / 60 * lect, 0)}°"
R["e5_aspa"] = f"≈ {coma(360 / 7, 0)}°"
foto = 240 * 2.5 / 3600
R["e11_foto"] = f"≈ {coma(foto, 3)} mAh"
R["e11_fotos"] = f"≈ {coma(30 * foto, 2)} mAh"
dorm = (14 + 15) * 1e-3 * 24
R["e11_dormida"] = f"≈ {coma(dorm, 2)} mAh"
dia = 30 * foto + dorm
R["e11_dia"] = f"≈ {coma(dia, 2)} mAh"
R["e11_dias"] = f"≈ {coma(0.8 * 3000 / dia, 0)} días"
d_mitad = 15 * foto + dorm
d_sinpir = 30 * foto + 14e-3 * 24
R["e11_mitad"] = f"≈ {coma(0.8 * 3000 / d_mitad, 0)} días"
R["e11_sinpir"] = f"≈ {coma(0.8 * 3000 / d_sinpir, 0)} días"
R["e12_uno"] = f"≈ {coma(1000 / (25 + 60), 1)} fps"
R["e12_dos"] = f"≈ {coma(1000 / 60, 1)} fps"
R["e12_ganancia"] = f"≈ {coma((25 + 60) / 60, 2)}"

print(json.dumps(R, ensure_ascii=False, indent=1))
