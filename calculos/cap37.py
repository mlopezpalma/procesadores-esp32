"""Capítulo 37 — LVGL a fondo: números calculados.

Datos de configuración (no calculados): proyectos/37a-lvgl-base (320 × 240, búferes de 24 líneas,
SPI a 40 MHz, LV_DEF_REFR_PERIOD = 20 ms) y 37d (20 kHz, bloques de 4096, trazas de 300 puntos).
Fuentes: soc_caps.h de ESP-IDF 5.5.6 (SOC_ADC_SAMPLE_FREQ_THRES_LOW/HIGH, SOC_ADC_DIGI_RESULT_BYTES).
Las fuentes tipográficas se miden en los .c generados por lv_font_conv (proyectos/37b-termostato).
SUPUESTO declarado en el texto: dibujar una franja de 24 líneas cuesta 2 ms de CPU.
Imprime un único JSON {clave: texto ya formateado}.
"""
import json
import re
import sys
from pathlib import Path

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI.parent / "python"))
from tactil import buses  # noqa: E402

RECURSOS = AQUI.parent / "proyectos" / "37b-termostato" / "src" / "recursos"


def es(x, dec=1):
    return f"{x:,.{dec}f}".replace(",", " ").replace(".", ",").replace("-", "−")


r = {}
W, H, LIN, F = 320, 240, 24, 40e6
buf = W * LIN * 2
r["buf_bytes"] = es(buf, 0) + " B"
r["buf_dos"] = es(2 * buf, 0) + " B"
r["marco_bytes"] = es(W * H * 2, 0) + " B"
r["buf_frac"] = es(LIN / H * 100, 0) + " %"
t_banda = buses.tiempo_envio_s(W * LIN, F)
r["t_banda"] = "≈ " + es(t_banda * 1e3, 2) + " ms"
r["n_bandas"] = str(H // LIN)
r["t_pantalla"] = "≈ " + es(t_banda * H / LIN * 1e3, 1) + " ms"
r["fps_tope_spi"] = "≈ " + es(1 / (t_banda * H / LIN), 1) + " fps"
r["fps_tope_refr"] = es(1000 / 20, 0) + " fps"
T_DIB = 2e-3                                    # SUPUESTO
n = H // LIN
t_un = n * (T_DIB + t_banda)


def dos_buferes(t_dib, t_env, n):
    """Dos búferes: la 1.ª franja se dibuja sola, cada una de las n − 1
    siguientes cuesta el mayor de los dos tiempos (dibujar la k+1 mientras
    se envía la k) y al final se envía la última. Igual que cap35.py."""
    return t_dib + (n - 1) * max(t_dib, t_env) + t_env


t_dos = dos_buferes(T_DIB, t_banda, n)
r["t_dib"] = es(T_DIB * 1e3, 0) + " ms"
r["t_un_buf"] = "≈ " + es(t_un * 1e3, 1) + " ms"
r["t_dos_buf"] = "≈ " + es(t_dos * 1e3, 1) + " ms"
r["fps_un_buf"] = "≈ " + es(1 / t_un, 1) + " fps"
r["fps_dos_buf"] = "≈ " + es(1 / t_dos, 1) + " fps"
r["ganancia_dos"] = "≈ " + es(t_un / t_dos, 2)
# Un botón de 100 × 40 que cambia: solo esa zona viaja
r["t_boton"] = "≈ " + es(buses.tiempo_envio_s(100 * 40, F) * 1e3, 1) + " ms"

# --- Fuentes e icono, medidos en los archivos generados --------------------------
for nombre in ("fuente_20", "fuente_48"):
    txt = (RECURSOS / f"{nombre}.c").read_text(encoding="utf-8")
    mapa = txt.split("glyph_bitmap[] = {", 1)[1].split("};", 1)[0]
    nbytes = len(re.findall(r"0x[0-9a-fA-F]+", mapa))
    glifos = len(re.findall(r"^\s*/\* U\+", mapa, re.M))
    r[f"{nombre}_bytes"] = "≈ " + es(nbytes / 1024, 1) + " KB"
    r[f"{nombre}_glifos"] = str(glifos)
r["icono_bytes"] = es(32 * 32 * 3, 0) + " B"
r["glifo20_bytes"] = es(20 * 20 * 4 / 8, 0) + " B"
# --- Osciloscopio ------------------------------------------------------------------
FS, PUNTOS, BLOQUE = 20000, 300, 4096
r["osc_fs"] = es(FS / 1000, 0) + " kHz"
r["osc_nyquist"] = es(FS / 2 / 1000, 0) + " kHz"
r["osc_ts"] = es(1e6 / FS, 0) + " µs"
for d in (1, 2, 5, 10):
    r[f"osc_div{d}"] = es(30 * d * 1e6 / FS / 1000, 1) + " ms/div"
    r[f"osc_ventana{d}"] = es(PUNTOS * d * 1e3 / FS, 0) + " ms"
r["osc_bloque_ms"] = "≈ " + es(BLOQUE / FS * 1e3, 1) + " ms"
r["osc_trazas_s"] = "≈ " + es(FS / BLOQUE, 1)
for d in (1, 10):
    r[f"osc_busqueda{d}"] = es(BLOQUE - PUNTOS * d, 0) + " muestras"
    r[f"osc_busqueda{d}_ms"] = "≈ " + es((BLOQUE - PUNTOS * d) / FS * 1e3, 1) + " ms"
r["osc_bytes_s_esp32"] = es(FS * 2 / 1000, 0) + " KB/s"
r["osc_bytes_s_s3"] = es(FS * 4 / 1000, 0) + " KB/s"
tau = 10e3 * 100e-9
r["rc_tau"] = es(tau * 1e3, 0) + " ms"
r["rc_fc"] = "≈ " + es(1 / (2 * 3.14159265 * tau), 0) + " Hz"
import math  # noqa: E402
a = math.exp(-0.5e-3 / tau)
# régimen: v_min = 3,3·(1−a)·a/(1−a²) … onda RC con 50 % de ciclo: extremos simétricos
v_max = 3.3 * (1 - a) / (1 - a * a)
r["rc_vmax"] = "≈ " + es(v_max, 2) + " V"
r["rc_vmin"] = "≈ " + es(3.3 - v_max, 2) + " V"
r["adc_min_esp32"] = es(20000, 0) + " Hz"
r["adc_max_s3"] = es(83333, 0) + " Hz"
r["adc_min_s3"] = es(611, 0) + " Hz"
# --- Mando del robot ------------------------------------------------------------------
r["rob_res"] = "≈ " + es(0.5 / 70 * 1000, 1) + " mm/s"
r["rob_perro_m"] = es(1.0 * 0.5, 1) + " m"
r["rob_ordenes"] = "10 órdenes/s"
r["rob_bytes_s"] = "≈ " + es(len("V,0.50,-1.00\n") * 10, 0) + " B/s"
# Ejercicios
r["e1_buf"] = es(480 * 48 * 2, 0) + " B"
r["e2_t"] = "≈ " + es(buses.tiempo_envio_s(320 * 240, 40e6) * 1e3, 1) + " ms"
r["e3_t"] = "≈ " + es(buses.tiempo_envio_s(200 * 60, 40e6) * 1e3, 2) + " ms"
r["e5_div"] = es(30 * 4 * 1e6 / 20000 / 1000, 0) + " ms/div"
r["e1_buf2"] = es(2 * 480 * 48 * 2, 0) + " B"
r["e2_fps"] = "≈ " + es(1 / buses.tiempo_envio_s(320 * 240, 40e6), 1) + " fps"
r["e3_fps"] = "≈ " + es(1 / buses.tiempo_envio_s(200 * 60, 40e6), 0) + " fps"
T4 = 4e-3
r["e4_un"] = "≈ " + es(n * (T4 + t_banda) * 1e3, 1) + " ms"
r["e4_dos"] = "≈ " + es(dos_buferes(T4, t_banda, n) * 1e3, 1) + " ms"
r["e4_ganancia"] = "≈ " + es(n * (T4 + t_banda) / dos_buferes(T4, t_banda, n), 2)
r["e5_ventana"] = es(300 * 4 * 1e3 / 20000, 0) + " ms"
r["e5_busqueda"] = es(4096 - 300 * 4, 0) + " muestras"
r["e6_fs_ef"] = es(20000 / 10 / 1000, 0) + " kHz"
r["e7_perro"] = es(0.3 / 1.0 * 1000, 0) + " ms"
r["e7_dist_100"] = es(1.0 * 0.1, 1) + " m"
txt = (RECURSOS / "fuente_20.c").read_text(encoding="utf-8")
nb = len(re.findall(r"0x[0-9a-fA-F]+", txt.split("glyph_bitmap[] = {", 1)[1].split("};", 1)[0]))
r["e8_por_glifo"] = "≈ " + es(nb / 191, 0) + " B"
r["e8_bpp2"] = "≈ " + es(nb / 2 / 1024, 1) + " KB"
r["e12_fb2"] = es(2 * 480 * 480 * 2, 0) + " B"
r["e12_parcial"] = es(480 * 48 * 2, 0) + " B"
print(json.dumps(r, ensure_ascii=False))
