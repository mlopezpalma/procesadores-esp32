"""Capítulo 35 (TFT en color): RGB565, ancho de banda SPI, DMA y doble
búfer, memoria, retroiluminación y archivos de datos.

Imprime un único JSON {clave: texto ya formateado} para el maquetador.
Datos de hojas de datos y fuentes:
  - ILI9341 V1.11: SPI de escritura twc mín. 100 ns (§18.3.4); GRAM de
    172 800 B (240 x 320 x 18 bits).
  - ST7789V v1.3: TSCYCW mín. 66 ns; ST7789VW v1.0: 16 ns (tabla 6).
  - ESP-IDF v5.5 (SPI Master): 80 MHz por IO MUX, 40 MHz por la matriz
    GPIO en el ESP32; LovyanGFX redondea a 80 MHz / n (Bus_SPI.hpp).
  - SRAM interna de cada variante: investigacion/variantes.json.
  - Tamaños de data/ de 35c y 35d: los archivos del repositorio.
Hipótesis (no son medidas):
  - 16 bits por píxel, 8 bits por byte, sin huecos entre bytes ni
    coste de órdenes (CASET/RASET/RAMWR son 11 bytes por ventana);
  - en el modelo de doble búfer, dibujar una franja cuesta T_DIB =
    2 ms de CPU (valor supuesto; el proyecto 35b lo mide).
"""
import json
import os

AQUI = os.path.dirname(os.path.abspath(__file__))
PROY = os.path.join(AQUI, "..", "proyectos")


def num(x, dec=1):
    return f"{x:.{dec}f}".replace(".", ",").replace("-", "−")


def miles(n):
    return f"{n:,}".replace(",", " ")


r = {}
W, H = 240, 320
B = W * H * 2
r["px"] = miles(W * H)
r["bytes_imagen"] = f"{miles(B)} B"
r["colores"] = miles(2 ** 16)
r["niveles_rb"] = "32"
r["niveles_g"] = "64"
r["bytes_18bit"] = f"{miles(W * H * 3)} B"
r["gram_ili"] = f"{miles(W * H * 18 // 8)} B"

# Frecuencias: lo que permite cada hoja de datos y lo que admite el ESP32
r["f_ili"] = f"{num(1 / 100e-9 / 1e6, 0)} MHz"
r["f_st7789v"] = f"≈ {num(1 / 66e-9 / 1e6, 1)} MHz"
r["f_st7789vw"] = f"{num(1 / 16e-9 / 1e6, 1)} MHz"


def redondeo_80(f):
    """La mayor 80 MHz / n que no supera f."""
    n = 1
    while 80e6 / n > f:
        n += 1
    return 80e6 / n


r["f_st7789v_lgfx"] = f"≈ {num(redondeo_80(1 / 66e-9) / 1e6, 2)} MHz"
for etiqueta, f in (("10", 10e6), ("13", redondeo_80(1 / 66e-9)),
                    ("26", 80e6 / 3), ("40", 40e6), ("80", 80e6)):
    t = B * 8 / f
    r[f"t_{etiqueta}"] = f"≈ {num(t * 1e3, 1)} ms"
    r[f"fps_{etiqueta}"] = f"≈ {num(1 / t, 1)}"
r["mbit_30fps"] = f"≈ {num(B * 8 * 30 / 1e6, 1)} Mbit/s"

# Medidor de 200 x 200 y franjas de 240 x 40
SPR = 200 * 200 * 2
r["spr_bytes"] = f"{miles(SPR)} B"
r["spr_ms_40"] = f"{num(SPR * 8 / 40e6 * 1e3, 0)} ms"
r["spr_fps_40"] = f"≈ {num(40e6 / (SPR * 8), 0)}"
FR = W * 40 * 2
r["franja_bytes"] = f"{miles(FR)} B"
r["dos_franjas"] = f"{miles(2 * FR)} B"
tx = FR * 8 / 40e6
r["franja_ms_40"] = f"≈ {num(tx * 1e3, 2)} ms"
T_DIB = 2e-3
r["t_dib"] = f"{num(T_DIB * 1e3, 0)} ms"
sin = 8 * (T_DIB + tx)
con = T_DIB + 7 * max(T_DIB, tx) + tx
r["modelo_sin_ms"] = f"≈ {num(sin * 1e3, 1)} ms"
r["modelo_sin_fps"] = f"≈ {num(1 / sin, 1)}"
r["modelo_con_ms"] = f"≈ {num(con * 1e3, 1)} ms"
r["modelo_con_fps"] = f"≈ {num(1 / con, 1)}"
r["modelo_mejora"] = f"≈ {num(sin / con, 2)}"

# Memoria: búfer de imagen completo frente a la SRAM interna
with open(os.path.join(AQUI, "..", "..", "investigacion",
                       "variantes.json"), encoding="utf-8") as f:
    variantes = {v["variante"]: v for v in json.load(f)}
for nom, clave in (("ESP32", "esp32"), ("ESP32-S3", "s3"),
                   ("ESP32-C3", "c3"), ("ESP32-H2", "h2")):
    kb = variantes[nom]["sram_interna"]["valor"]
    r[f"frac_{clave}"] = f"≈ {num(100 * B / (kb * 1024), 0)} %"
    r[f"sram_{clave}"] = f"{kb} KB"

# Errores de cuantificación al pasar a 5 y 6 bits
r["paso_5"] = f"{256 // 32}"
r["paso_6"] = f"{256 // 64}"

# Retroiluminación: gamma 2,2 con 10 bits
for p in (50, 25, 10):
    c = round((p / 100) ** 2.2 * 1023)
    r[f"gamma_{p}"] = f"{c}"
    r[f"gamma_{p}_pct"] = f"≈ {num(100 * c / 1023, 1)} %"
r["pwm_periodo_us"] = f"{num(1e6 / 5000, 0)} µs"

# Archivos de data/
def tam(*ruta):
    return os.path.getsize(os.path.join(PROY, *ruta))


jpg = tam("35c-tft-imagenes", "data", "prueba.jpg")
png = tam("35c-tft-imagenes", "data", "icono.png")
r["jpg_bytes"] = f"{miles(jpg)} B"
r["jpg_raw"] = f"{miles(240 * 160 * 2)} B"
r["jpg_ratio"] = f"≈ {num(240 * 160 * 2 / jpg, 0)}"
r["png_bytes"] = f"{miles(png)} B"
r["png_raw"] = f"{miles(96 * 96 * 4)} B"
r["vlw24"] = f"{miles(tam('35d-tft-medidor-dos-nucleos', 'data', 'Sans24.vlw'))} B"
r["vlw48"] = f"{miles(tam('35d-tft-medidor-dos-nucleos', 'data', 'Sans48.vlw'))} B"
r["vlw_cabecera"] = "24 B"
r["vlw_por_glifo"] = "28 B"

r["littlefs_mb"] = f"≈ {num(0x1E0000 / 1e6, 1)} MB"
r["muestras_retraso"] = f"≈ {num(SPR * 8 / 40e6 * 1000, 0)}"
# Dos núcleos: muestras por segundo y operaciones del FIR
r["fir_mac_s"] = miles(64 * 1000)

# Ejercicios
# e2: 320 x 240 a 40 MHz, refresco solo de un rectángulo de 100 x 50
r["e2_t"] = f"≈ {num(100 * 50 * 2 * 8 / 40e6 * 1e3, 2)} ms"
# e5: 480 x 320 (ILI9488 a 18 bits por SPI, 3 bytes por píxel) a 40 MHz
t5 = 480 * 320 * 3 * 8 / 40e6
r["e5_t"] = f"≈ {num(t5 * 1e3, 1)} ms"
r["e5_fps"] = f"≈ {num(1 / t5, 1)}"
# e7: franja de 240 x 20: memoria y tiempo
r["e7_bytes"] = f"{miles(240 * 20 * 2)} B"
r["e7_ms"] = f"≈ {num(240 * 20 * 2 * 8 / 40e6 * 1e3, 2)} ms"
# e9: conversiones de color
r["e9_naranja"] = f"0x{((255 & 0xF8) << 8) | ((165 & 0xFC) << 3) | (0 >> 3):04X}"
r["e9_gris"] = f"0x{((128 & 0xF8) << 8) | ((128 & 0xFC) << 3) | (128 >> 3):04X}"

# e2: fracción del rectángulo frente a la pantalla
r["e2_frac"] = f"≈ {num(100 * 100 * 50 / (W * H), 1)} %"
# e4: 20 MHz
t20 = B * 8 / 20e6
r["t_20"] = f"≈ {num(t20 * 1e3, 1)} ms"
r["fps_20"] = f"≈ {num(1 / t20, 1)}"
# e8: modelo con 1 ms y 5 ms de dibujo por franja
for td in (1e-3, 5e-3):
    k = f"{td * 1e3:.0f}"
    sin_ = 8 * (td + tx)
    con_ = td + 7 * max(td, tx) + tx
    r[f"e8_sin_{k}"] = f"≈ {num(sin_ * 1e3, 1)} ms"
    r[f"e8_con_{k}"] = f"≈ {num(con_ * 1e3, 1)} ms"
    r[f"e8_mejora_{k}"] = f"≈ {num(sin_ / con_, 2)}"
r["e8_sin_0"] = f"≈ {num(8 * tx * 1e3, 1)} ms"
# e9: vuelta de 0x8410 a 24 bits repitiendo los bits altos
c = 0x8410
r5, g6, b5 = (c >> 11) & 0x1F, (c >> 5) & 0x3F, c & 0x1F
r["e9_vuelta"] = f"({(r5 << 3) | (r5 >> 2)}, {(g6 << 2) | (g6 >> 4)}, {(b5 << 3) | (b5 >> 2)})"
# e10: fotos en la partición
r["e10_jpg"] = f"≈ {miles(0x1E0000 // jpg)}"
r["e10_raw"] = f"≈ {0x1E0000 // (240 * 160 * 2)}"
# e13: gráfica de 240 x 120 a 30 imágenes/s en un C3
g = 240 * 120 * 2
r["e13_bytes"] = f"{miles(g)} B"
r["e13_dos"] = f"{miles(2 * g)} B"
r["e13_frac_c3"] = f"≈ {num(100 * g / (400 * 1024), 0)} %"
r["e13_frac_c3_dos"] = f"≈ {num(100 * 2 * g / (400 * 1024), 0)} %"
r["e13_ms"] = f"≈ {num(g * 8 / 40e6 * 1e3, 2)} ms"
r["e13_periodo"] = f"≈ {num(1000 / 30, 1)} ms"
r["e13_frac_bus"] = f"≈ {num(100 * (g * 8 / 40e6) * 30, 0)} %"
r["e13_resto"] = f"≈ {num(1000 / 30 - g * 8 / 40e6 * 1e3, 1)} ms"
# e14: blanco sobre azul con alfa 128
a = 128 / 255
r["e14_mezcla"] = f"({round(a * 255)}, {round(a * 255)}, 255)"
r["e14_alfa"] = f"≈ {num(a, 3)}"

print(json.dumps(r, ensure_ascii=False))
