"""Capítulo 45 — Bluetooth: fundamentos y ejemplos.

Imprime un único JSON {clave: texto ya formateado} que el capítulo
cita con {=cap45.clave}. Los modelos están en python/ble/enlace.py.

Hipótesis y fuentes:
- Core Specification 6.0: canales LE (Vol 6 Part A §2 y Part B
  §1.4.1), paquete 1M (Part B §2.1), T_IFS 150 µs (Part B §4.1.1),
  intervalo de conexión 7,5 ms-4 s en pasos de 1,25 ms, supervision
  timeout 100 ms-32 s en pasos de 10 ms y mayor que
  (1 + latencia)·intervalo·2 (Part B §4.5.1-4.5.2), latencia máxima
  499 (Vol 4 Part E), anuncio de 20 ms a 10,24 s en pasos de
  0,625 ms (Vol 4 Part E), ATT_MTU por defecto 23 (Vol 3 Part G
  §5.2.1), notificación = 3 B de cabecera (Vol 3 Part F §3.4.7.1),
  BR/EDR 79 canales y 1600 saltos/s (Vol 2 Part A §2; Vol 1 Part A).
- WiFi: canal n en 2407 + 5·n MHz; OFDM de 312,5 kHz con 52
  subportadoras ocupadas (802.11g) o 56 (802.11n HT20).
- Corrientes de la radio del ESP32-C6 (hoja de datos v1.6, tabla
  5-8, ciclo del 100 %): TX a 0 dBm 130 mA, RX 71 mA. Se suponen
  durante todo el paquete y durante T_IFS (escucha). No incluyen el
  arranque de la radio ni la CPU: es una cota inferior.
"""
import json
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "python"))

from ble import enlace  # noqa: E402


def coma(x, dec=1):
    return f"{x:.{dec}f}".replace(".", ",")


def miles(x):
    return f"{x:,.0f}".replace(",", " ")


out = {}

# --- Canales ---
for k in (37, 38, 39):
    out[f"f{k}"] = f"{enlace.frecuencia_le(k)} MHz"
for c in (1, 6, 11):
    out[f"wifi{c}"] = f"{enlace.frecuencia_wifi(c)} MHz"
for norma in ("g", "n"):
    s = enlace.semiancho_wifi(norma)
    out[f"semiancho_{norma}"] = f"≈ {coma(s, 2)} MHz"
    out[f"ocupado_{norma}"] = f"≈ {coma(2 * s, 1)} MHz"
    for k in (37, 38, 39):
        m = enlace.margen_anuncio(k, norma=norma)
        out[f"margen{k}_{norma}"] = f"≈ {coma(m, 2)} MHz"
pisados = [k for k in range(37)
           if enlace.margen_anuncio(k, norma="n") < 0]
out["datos_pisados"] = str(len(pisados))
out["datos_libres"] = str(37 - len(pisados))
libres = [k for k in range(37) if k not in pisados]
out["datos_libres_lista"] = ", ".join(str(k) for k in libres)
out["bredr_dwell"] = f"{coma(1e6 / 1600, 0)} µs"

# --- Modulación: índice 0,5 a 1 Msímbolo/s ---
out["desviacion"] = f"unos {coma(0.5 * 1e6 / 1e3, 0)} kHz"
# LED rojo supuesto de 2 V con 330 ohm a 3,3 V
out["i_led"] = f"≈ {coma((3.3 - 2.0) / 330 * 1000, 1)} mA"

# --- Tiempos en el aire ---
out["t_vacio"] = f"{coma(enlace.tiempo_paquete_us(2), 0)} µs"
out["t_anuncio31"] = f"{coma(enlace.tiempo_paquete_us(39), 0)} µs"
ev = enlace.evento_anuncio_us(31)
out["evento31"] = f"{miles(ev)} µs"
out["ocupa_100ms"] = f"≈ {coma(ev / 100e3 * 100, 1)} %"
out["t_251_1m"] = f"{miles(enlace.tiempo_paquete_us(253))} µs"

# --- Anuncio de 45b ---
out["ad_45b"] = f"{3 + 18} B"
out["ad_45b_libres"] = f"{31 - 21} B"
out["ad_nombre"] = f"{2 + len('Fabrica-45b')} B"

# --- Parámetros de conexión ---
out["n_intervalos"] = str(int((4000 - 7.5) / 1.25) + 1)
out["anuncio_min"] = f"{coma(32 * 0.625, 0)} ms"
out["anuncio_max"] = f"{coma(16384 * 0.625 / 1000, 2)} s"
# 45b pide 24-40 x 1,25 ms y 400 x 10 ms.
out["p45b_min"] = f"{coma(24 * 1.25, 0)} ms"
out["p45b_max"] = f"{coma(40 * 1.25, 0)} ms"
out["p45b_to"] = f"{coma(400 * 10 / 1000, 0)} s"
out["p45b_to_min"] = f"{coma(2 * 1 * 40 * 1.25, 0)} ms"
# 45c pide 12-24 x 1,25 ms.
out["p45c_min"] = f"{coma(12 * 1.25, 0)} ms"
out["p45c_max"] = f"{coma(24 * 1.25, 0)} ms"

# --- Consumo de la radio en conexión (cota inferior) ---
I_TX, I_RX = 130.0, 71.0          # mA, ESP32-C6, tabla 5-8
t_vacio = enlace.tiempo_paquete_us(2)
q_evento = (t_vacio * I_RX + enlace.T_IFS_US * I_RX
            + t_vacio * I_TX) / 1000      # µC (mA·µs / 1000)
out["q_evento"] = f"≈ {coma(q_evento, 1)} µC"
for ms, lat in ((7.5, 0), (30, 0), (100, 0), (1000, 0), (30, 4)):
    i_ua = q_evento / ((1 + lat) * ms / 1000)
    clave = f"i_{str(ms).replace('.', '_')}_{lat}"
    out[clave] = (f"≈ {coma(i_ua / 1000, 2)} mA" if i_ua >= 1000
                  else f"≈ {coma(i_ua, 0)} µA")
out["ratio_75_1000"] = f"{coma(1000 / 7.5, 0)}"

# --- GATT y MTU ---
out["util23"] = f"{23 - 3} B"
out["util247"] = f"{247 - 3} B"
out["util_dle"] = f"{enlace.util_por_paquete(247, 251)} B"

# --- Seguridad ---
out["passkey_p"] = "1 entre 10⁶"
out["mac_bits"] = "48 bits"

# --- Audio A2DP hacia I2S ---
pcm = 44100 * 16 * 2
out["pcm_kbit"] = f"{coma(pcm / 1000, 1)} kbit/s"
out["bclk"] = f"{coma(pcm / 1e6, 4)} MHz"

# --- Ejercicios ---
out["e1_0"] = f"{enlace.frecuencia_le(0)} MHz"
out["e1_12"] = f"{enlace.frecuencia_le(12)} MHz"
out["e1_36"] = f"{enlace.frecuencia_le(36)} MHz"
t28 = enlace.tiempo_paquete_us(2 + 6 + 20)
out["e6_t"] = f"{coma(t28, 0)} µs"
out["e6_ev"] = f"{coma(3 * t28, 0)} µs"
out["e6_frac"] = f"≈ {coma(3 * t28 / 100e3 * 100, 2)} %"
to_min = (1 + 4) * 50 * 2
out["e7_min"] = f"{to_min} ms"
out["e7_elegido"] = f"{math.floor(to_min / 10) * 10 + 10} ms"
for ms, lat in ((100, 0), (20, 4)):
    out[f"e8_{ms}_{lat}"] = (
        f"≈ {coma(q_evento / ((1 + lat) * ms / 1000), 0)} µA")
out["e9_tmin"] = f"≈ {coma(q_evento / 1000 * 1000, 1)} ms"
lat9 = 9
out["e9_reposo"] = (
    f"≈ {coma(q_evento / ((1 + lat9) * 15 / 1000), 0)} µA")
out["e9_to"] = f"{2 * (1 + lat9) * 15} ms"
out["e9_bajada"] = f"{(1 + lat9) * 15} ms"
out["e10_23"] = str(math.ceil(200 / 20))
out["e10_247"] = str(math.ceil(200 / 244))

pcm48 = 48000 * 16 * 2
out["e13_pcm"] = f"{coma(pcm48 / 1000, 0)} kbit/s"
out["e13_bclk"] = f"{coma(pcm48 / 1e6, 3)} MHz"
out["e3_fab"] = f"{2 + len('Fab')} B"

print(json.dumps(out, ensure_ascii=False, indent=1))
