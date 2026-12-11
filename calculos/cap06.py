"""Capítulo 6 — números calculados: cuantificación del ADC, filtros, DAC y generador de onda.

Hipótesis en cada bloque. Datos del chip: 12 bits de ADC (variantes.json), 8 bits de DAC (variantes.json),
tiempo de dac_oneshot_output_voltage «7~11 us on ESP32 and 10~21 us on ESP32-S2» (driver/dac_oneshot.h, ESP-IDF 5.5).
Imprime un único JSON {clave: texto ya formateado}.
"""
import json
import math


def es(x, dec=1):
    return f"{x:.{dec}f}".replace(".", ",").replace("-", "−")


r = {}
# --- Cuantificación ---------------------------------------------------------
N = 12
niveles = 2**N
r["niveles_12"] = f"{niveles:,}".replace(",", " ")
# Hipótesis de fondo de escala para el ejemplo: 3,3 V (no es un dato del chip: el rango real depende de la atenuación).
vfs = 3.3
lsb = vfs / niveles
r["lsb_3v3"] = f"≈ {es(lsb * 1e3, 2)} mV"
r["ruido_q_3v3"] = f"≈ {es(lsb / math.sqrt(12) * 1e3, 2)} mV"
r["sqrt12"] = f"≈ {es(math.sqrt(12), 2)}"
r["snr_ideal_12"] = f"≈ {es(6.02 * N + 1.76, 1)} dB"
# Atenuación de 12 dB: factor de tensión 10^(12/20)
r["factor_12db"] = f"≈ {es(10 ** (12 / 20), 2)}"
# Error de la conversión «ingenua» si el fondo real fuese 3,1 V en vez de 3,3 V (hipótesis para el ejemplo)
r["err_ingenuo_3v1"] = f"≈ {es((3.3 / 3.1 - 1) * 100, 1)} %"

# --- Divisor de tensión para medir 0-12 V ----------------------------------
R_alta, R_baja = 100e3, 22e3
k = R_baja / (R_alta + R_baja)
r["div_k"] = f"≈ {es(k, 3)}"
r["div_12v"] = f"≈ {es(12 * k, 2)} V"
r["div_rth"] = f"≈ {es(R_alta * R_baja / (R_alta + R_baja) / 1e3, 1)} kΩ"

# --- Filtros ---------------------------------------------------------------
fs = 1000.0
Nm = 16
alfa = 1 / 16
r["fs"] = "1 kHz"
r["media_retardo"] = f"{es((Nm - 1) / 2 / fs * 1e3, 1)} ms"
r["media_cero"] = f"{es(fs / Nm, 1)} Hz"
r["media_ruido"] = f"{es(math.sqrt(Nm), 0)}"
r["media_n50"] = str(int(fs / 50))
r["media_n50_retardo"] = f"{es((fs / 50 - 1) / 2 / fs * 1e3, 1)} ms"
tau = -1 / (fs * math.log(1 - alfa))
r["exp_tau"] = f"≈ {es(tau * 1e3, 1)} ms"
r["exp_ruido"] = f"≈ {es(1 / math.sqrt(alfa / (2 - alfa)), 2)}"
# Frecuencia de corte de -3 dB del exponencial: |H| = alfa / |1 - (1-alfa) e^{-jw}| = 1/sqrt2
a = 1 - alfa
# resolver cos(w) = (1 + a^2 - 2*alfa^2) / (2a)
cw = (1 + a * a - 2 * alfa * alfa) / (2 * a)
fc = math.acos(cw) * fs / (2 * math.pi)
r["exp_fc"] = f"≈ {es(fc, 1)} Hz"
# Respuesta al escalón: muestras para llegar al 95 %
r["exp_n95"] = f"≈ {math.ceil(math.log(0.05) / math.log(1 - alfa))}"
r["media_n95"] = f"{math.ceil(0.95 * Nm)}"
# Memoria
r["media_bytes"] = f"{Nm * 2 + 4 + 4}"

# --- DAC -------------------------------------------------------------------
# Salida ideal de un DAC de 8 bits con referencia 3,3 V (hipótesis: VDD = 3,3 V, salida ideal)
r["dac_lsb"] = f"≈ {es(3.3 / 255 * 1e3, 1)} mV"
r["dac_niveles"] = "256"
puntos, fm = 100, 10000
r["dac_frec_seno"] = f"{es(fm / puntos, 0)} Hz"
r["dac_periodo_isr"] = f"{es(1e6 / fm, 0)} µs"
# Carga de CPU si se usara dac_oneshot_output_voltage dentro de la ISR (7-11 µs y 10-21 µs, cabecera del driver)
r["dac_carga_esp32"] = f"{es(7 / (1e6 / fm) * 100, 0)}–{es(11 / (1e6 / fm) * 100, 0)} %"
r["dac_carga_s2"] = f"{es(10 / (1e6 / fm) * 100, 0)}–{es(21 / (1e6 / fm) * 100, 0)} %"
# Primera imagen del muestreo: fm - f
r["dac_imagen"] = f"{es((fm - fm / puntos) / 1e3, 1)} kHz"
# Filtro RC de reconstrucción: R = 1 kΩ, C = 47 nF (hipótesis de montaje)
R, C = 1e3, 47e-9
fc_rc = 1 / (2 * math.pi * R * C)
r["rc_fc"] = f"≈ {es(fc_rc / 1e3, 2)} kHz"
H = lambda f: 1 / math.sqrt(1 + (f / fc_rc) ** 2)
r["rc_aten_imagen"] = f"≈ {es(20 * math.log10(H(fm - fm / puntos)), 1)} dB"
r["rc_aten_seno"] = f"≈ {es(20 * math.log10(H(fm / puntos)), 3)} dB"

# --- Táctil ----------------------------------------------------------------
# Capacidad de un dedo frente a un electrodo plano: modelo de placas paralelas (hipótesis didáctica):
# área 1 cm², separación 1 mm de plástico con er = 3.
eps0 = 8.854e-12
Cd = eps0 * 3 * 1e-4 / 1e-3
r["c_dedo"] = f"≈ {es(Cd * 1e12, 1)} pF"

# --- Números de las soluciones --------------------------------------------
r["e1_lsb_25"] = f"≈ {es(2.5 / 4096 * 1e3, 2)} mV"
r["e1_lsb_10b"] = f"≈ {es(3.3 / 1024 * 1e3, 2)} mV"
r["e4_vbat"] = f"≈ {es(2.0 / k, 2)} V"
r["e4_vmax"] = f"≈ {es(3.0 / k, 1)} V"
r["e7_puntos"] = str(int(fm / 50))
for nombre, a in (("16", 1 / 16), ("8", 1 / 8)):
    n95 = math.ceil(math.log(0.05) / math.log(1 - a))
    r[f"e9_n_{nombre}"] = str(n95)
    r[f"e9_t_{nombre}"] = f"{es(n95 / 10, 1)} s"
    r[f"e9_ruido_{nombre}"] = f"≈ {es(1 / math.sqrt(a / (2 - a)), 2)}"
fm50 = 50 * 100
r["e11_fm"] = f"{es(fm50 / 1e3, 0)} kHz"
r["e11_imagen"] = f"{es((fm50 - 50) / 1e3, 2)} kHz"
r["e11_aten"] = f"≈ {es(20 * math.log10(H(fm50 - 50)), 1)} dB"

print(json.dumps(r, ensure_ascii=False))
