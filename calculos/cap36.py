"""Capítulo 36 — Pantallas táctiles: números calculados.

Fuentes de los datos (no calculados):
- XPT2046 (hoja de datos de XPTEK): ADC SAR de 12 bits y 125 kHz; 16 ciclos de DCLK por conversión
  (figura 14); ecuación 3: R_touch = R_X-plate · (X/4096) · (Z2/Z1 − 1).
- FT6236/FT6336 (FocalTech D-FT6X36-DataSheet V0.3): autocapacidad, hasta 100 Hz de informe.
- GT911 (Goodix): 26 electrodos emisores y 14 receptores, 5 dedos, 100 Hz; vidrio de 0,55 a 2 mm.
- CST816S (Hynitron, rev. 1.4): autocapacidad, 13 canales, > 100 Hz, I2C de 10 a 400 kHz.
- ILI9341 (v1.11, 18.3.4): ciclo de reloj SPI de escritura ≥ 100 ns. ST7789V: TSCYCW ≥ 66 ns y TWC (8080) ≥ 66 ns.
- Waveshare ESP32-S3-Touch-LCD-4.3 (waveshare_rgb_lcd_port.h): 800 × 480, PCLK 16 MHz, porches 4/8/8 y 4/8/8.
- LovyanGFX 1.3.1 (autodetección del CoreS3): ILI9342C por SPI a 40 MHz de escritura.
SUPUESTOS (marcados en el texto): panel resistivo con R_X = 300 Ω y la geometría de PanelSimulado
(python/tactil/calibracion.py); electrodo capacitivo de 5 × 5 mm, vidrio de 1,1 mm con εr = 7,
dedo de 50 mm² de contacto.
Imprime un único JSON {clave: texto ya formateado}.
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "python"))
from tactil import buses, calibracion as cal  # noqa: E402


def es(x, dec=1):
    return f"{x:,.{dec}f}".replace(",", " ").replace(".", ",").replace("-", "−")


r = {}
# --- XPT2046 ---------------------------------------------------------------
r["xpt_niveles"] = "4096"
r["xpt_dclk_125k"] = es(125e3 * 16 / 1e6, 0) + " MHz"
CICLOS_LECTURA = 8 + 16            # orden de 8 bits y 16 bits leídos
f_t = 1e6                          # T_SPI_HZ del proyecto 36a
t_conv = CICLOS_LECTURA / f_t
r["xpt_t_conv"] = es(t_conv * 1e6, 0) + " µs"
n_conv = 4 * 5 + 1                 # X, Y, Z1, Z2 con mediana de 5, y la de apagado
r["xpt_n_conv"] = str(n_conv)
t_lect = n_conv * t_conv
r["xpt_t_lectura"] = "≈ " + es(t_lect * 1e6, 0) + " µs"
r["xpt_ocupacion"] = "≈ " + es(t_lect * 100 / 0.010, 0) + " %"
# divisor resistivo: el ADC ve V = Vref·x/L
r["xpt_lsb_mv"] = "≈ " + es(3300 / 4096, 2) + " mV"
# presión (ecuación 3), ejemplo
RX, X, Z1, Z2 = 300.0, 2000, 500, 1500
r["rt_ej"] = "≈ " + es(RX * X / 4096 * (Z2 / Z1 - 1), 0) + " Ω"
r["rt_ej_fuerte"] = "≈ " + es(RX * X / 4096 * (1100 / 600 - 1), 0) + " Ω"
# resolución del panel simulado
p = cal.PanelSimulado()
r["cuentas_px_x"] = "≈ " + es(p.escala_x, 1)
r["cuentas_px_y"] = "≈ " + es(p.escala_y, 1)

# --- Calibración con el panel simulado ---------------------------------------
obj = cal.puntos_objetivo(320, 240)
cr = [p.crudo(*q) for q in obj]
k = cal.afin_tres_puntos(cr, obj)
for i, ((xs, ys), (xr, yr)) in enumerate(zip(obj, cr), 1):
    r[f"cal_p{i}"] = f"({xs}, {ys})"
    r[f"cal_r{i}"] = f"({es(xr, 0)}; {es(yr, 0)})"
for nombre in "abcdef":
    v = getattr(k, nombre)
    r[f"cal_{nombre}"] = es(v, 5 if nombre in "abde" else 1)
r["cal_det"] = "≈ " + es(cal.determinante(cr) / 1e6, 2) + " · 10⁶"
xs, ys = k.aplicar(*p.crudo(160, 120))
r["cal_centro"] = f"({es(xs, 2)}; {es(ys, 2)})"
# sin calibrar, con solo escalas nominales (0→0, 4095→319): error en una esquina
xr0, yr0 = p.crudo(300, 220)
r["cal_sin"] = "≈ " + es(abs(xr0 * 320 / 4096 - 300), 0) + " px"

# --- Capacitivo: capacidad de placas paralelas (SUPUESTOS) --------------------
E0 = 8.854e-12
er, d = 7.0, 1.1e-3
r["c_electrodo"] = "≈ " + es(E0 * er * 25e-6 / d * 1e12, 2) + " pF"
r["c_dedo"] = "≈ " + es(E0 * er * 50e-6 / d * 1e12, 1) + " pF"
r["c_dedo_055"] = "≈ " + es(E0 * er * 50e-6 / 0.55e-3 * 1e12, 1) + " pF"
r["c_dedo_2"] = "≈ " + es(E0 * er * 50e-6 / 2e-3 * 1e12, 1) + " pF"
r["gt911_nodos"] = str(26 * 14)
r["gt911_canales"] = str(26 + 14)
# I2C: leer un punto del GT911 = escribir 2 bytes de registro y leer 1 + 8 (≈ 9 bits por byte)
bytes_i2c = (1 + 2) + (1 + 1 + 8)
r["i2c_t_punto"] = "≈ " + es(bytes_i2c * 9 / 400e3 * 1e6, 0) + " µs"
r["i2c_t_5"] = "≈ " + es(((1 + 2) + (1 + 1 + 8 * 5)) * 9 / 400e3 * 1e6, 0) + " µs"
r["informe_ms"] = es(1000 / 100, 0) + " ms"

# --- Buses de pantalla ---------------------------------------------------------
casos = {
    "cyd40": buses.fps_spi(320, 240, 40e6),
    "cyd10": buses.fps_spi(320, 240, 1 / 100e-9),
    "cyd80": buses.fps_spi(320, 240, 80e6),
    "tds3": buses.fps_i80(170, 320, 15e6),
    "tds3_spi": buses.fps_spi(170, 320, 1 / 66e-9),
    "ws43": buses.fps_rgb(800, 480, 16e6, 4, 8, 8, 4, 8, 8),
    "ws43_spi": buses.fps_spi(800, 480, 80e6),
}
for c, v in casos.items():
    r[f"fps_{c}"] = "≈ " + es(v, 1) + " fps"
r["f_ili_max"] = es(1 / 100e-9 / 1e6, 0) + " MHz"
r["f_st_max"] = "≈ " + es(1 / 66e-9 / 1e6, 1) + " MHz"
r["bits_cyd"] = es(320 * 240 * 16 / 1e6, 4).rstrip("0") + " Mbit"
r["bytes_cyd"] = es(320 * 240 * 2, 0) + " B"
r["t_cyd40"] = "≈ " + es(320 * 240 * 16 / 40e6 * 1e3, 1) + " ms"
r["ws43_total"] = f"{800 + 4 + 8 + 8} × {480 + 4 + 8 + 8}"
r["ws43_fb"] = es(800 * 480 * 2, 0) + " B"
r["ws43_caudal"] = es(buses.caudal_rgb_bytes(16e6) / 1e6, 0) + " MB/s"
r["ws43_activo"] = "≈ " + es(800 * 480 / ((800 + 20) * (480 + 20)) * 100, 1) + " %"
r["tds3_bits"] = es(170 * 320 * 16 / 1e3, 1) + " kbit"
r["tds3_ganancia"] = "≈ " + es(casos["tds3"] / casos["tds3_spi"], 1)
# Ejercicios
r["e3_fps"] = "≈ " + es(buses.fps_spi(240, 240, 62.5e6), 1) + " fps"
r["e4_fps"] = "≈ " + es(buses.fps_rgb(480, 480, 12e6, 8, 20, 10, 8, 10, 10), 1) + " fps"
r["e4_caudal"] = es(buses.caudal_rgb_bytes(12e6) / 1e6, 0) + " MB/s"
r["e4_fb"] = es(480 * 480 * 2, 0) + " B"
r["e5_r"] = "≈ " + es(450 * 1500 / 4096 * (2600 / 800 - 1), 0) + " Ω"
r["e6_t"] = "≈ " + es(170 * 320 * 16 / 8 / 20e6 * 1e3, 2) + " ms"
r["e6_fps"] = "≈ " + es(buses.fps_i80(170, 320, 20e6), 0) + " fps"
r["e7_dclk"] = es(30e3 * 16 / 1e6, 2) + " MHz"
r["e2_lecturas"] = "≈ " + es(1 / t_lect, 0) + " lecturas/s"
r["e7_det"] = es(cal.determinante([(500, 3500), (2000, 2000), (3500, 500)]), 0)
k8 = cal.Afin(0.08646, 0.00175, -22.1, 0.00226, -0.06664, 259.4)
u8, v8 = k8.aplicar(2000, 2000)
r["e8_px"] = f"({es(u8, 1)}; {es(v8, 1)})"
r["e12_zona_spi_ms"] = "≈ " + es(buses.tiempo_envio_s(200 * 120, 40e6) * 1e3, 1) + " ms"
r["e12_zona_spi_fps"] = "≈ " + es(1 / buses.tiempo_envio_s(200 * 120, 40e6), 0) + " fps"
r["e12_zona_i80_ms"] = "≈ " + es(buses.tiempo_envio_s(200 * 120, 15e6 * 8) * 1e3, 1) + " ms"
r["e12_zona_i80_fps"] = "≈ " + es(1 / buses.tiempo_envio_s(200 * 120, 15e6 * 8), 0) + " fps"
r["e12_full_spi"] = "≈ " + es(buses.fps_spi(480, 320, 40e6), 1) + " fps"
r["e12_full_i80"] = "≈ " + es(buses.fps_i80(480, 320, 15e6), 1) + " fps"
print(json.dumps(r, ensure_ascii=False))
