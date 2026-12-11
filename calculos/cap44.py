"""Capítulo 44 — ESP-NOW: tiempo en el aire, caudal, alcance y batería.

Imprime un único JSON {clave: texto ya formateado} que el capítulo
cita con {=cap44.clave}.

Fuentes:
- Trama ESP-NOW (43 B de cabeceras, ≤ 250 B de datos en v1.0) y
  tasa predeterminada de 1 Mbit/s: guía de ESP-IDF v5.5, «ESP-NOW».
- 802.11b, preámbulo y cabecera PLCP largos: 192 µs; aSIFSTime 10 µs;
  aSlotTime 20 µs; aCWmin 31 (IEEE Std 802.11b-1999, §18.2.2 y
  §18.3.3). DIFS = SIFS + 2·ranura = 50 µs. ACK: 14 B.
- ESP32-C3 (hoja de datos v2.5): potencia de 802.11b a 1 Mbit/s,
  21 dBm (tabla 6-2); sensibilidad, −98,4 dBm (tabla 6-4); TX a
  21 dBm, 335 mA de pico; RX, 84 mA (tabla 5-7); CPU a 160 MHz con
  la radio apagada, 23 mA (tabla 5-8); deep sleep, de
  investigacion/variantes.json.
- LR: «about 4 dB» más de sensibilidad que 802.11b y 1/2 o 1/4 Mbit/s
  (guía de ESP-IDF v5.5, «Wi-Fi Driver», Long Range).

HIPÓTESIS (a medir en placa): antenas de 0 dBi; margen de 10 dB;
exponente de pérdidas n = 3 en interior; tiempos del despertar del
sensor 44d; regulador de 5 µA y batería de 1000 mAh al 80 %, como en
el capítulo de memoria y bajo consumo.
"""
import json
import math
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "python"))
from espnow.trama import SOBRECARGA, tiempo_en_aire_us  # noqa: E402

VARIANTES = RAIZ.parent / "investigacion" / "variantes.json"
R = {}


def coma(x, dec=1):
    t = f"{x:,.{dec}f}".replace(",", " ").replace(".", ",")
    return t if abs(x) >= 10000 else t.replace(" ", "")


# --- 1. Tiempo en el aire y caudal a 1 Mbit/s ------------------------------
PRE, SIFS, RANURA, CWMIN, ACK = 192, 10, 20, 31, 14
DIFS = SIFS + 2 * RANURA
BACKOFF = CWMIN / 2 * RANURA             # espera media
t_ack = PRE + ACK * 8
R["sobrecarga"] = f"{SOBRECARGA} B"
R["difs"] = f"{DIFS} µs"
R["backoff"] = coma(BACKOFF, 0) + " µs"
R["t_ack"] = f"{t_ack:.0f} µs"
for n in (0, 12, 250):
    R[f"aire_{n}"] = coma(tiempo_en_aire_us(n), 0) + " µs"
for n in (12, 250):
    uni = DIFS + BACKOFF + tiempo_en_aire_us(n) + SIFS + t_ack
    dif = DIFS + BACKOFF + tiempo_en_aire_us(n)
    R[f"ciclo_uni_{n}"] = coma(uni, 0) + " µs"
    R[f"ciclo_dif_{n}"] = coma(dif, 0) + " µs"
    R[f"caudal_uni_{n}"] = "≈ " + coma(n / uni * 1e6 / 1000, 1) + " kB/s"
    R[f"caudal_dif_{n}"] = "≈ " + coma(n / dif * 1e6 / 1000, 1) + " kB/s"
    R[f"tramas_s_uni_{n}"] = "≈ " + coma(1e6 / uni, 0)
R["eficiencia_250"] = "≈ " + coma(
    100 * 250 * 8 / (DIFS + BACKOFF + tiempo_en_aire_us(250) + SIFS
                     + t_ack), 0) + " %"
# Ida y vuelta mínima del ping 44b (13 B): dos tramas con ACK
t13 = DIFS + BACKOFF + tiempo_en_aire_us(13) + SIFS + t_ack
R["rtt_min_aire"] = "≈ " + coma(2 * t13 / 1000, 2) + " ms"
R["ida_13"] = "≈ " + coma(t13, 0) + " µs"
# LR a 250 kbit/s: solo la parte de datos (el preámbulo LR no está
# documentado): cota inferior
R["lr_datos_250"] = "≥ " + coma((SOBRECARGA + 250) * 8 / 0.25 / 1000, 1) \
    + " ms"
R["lr_datos_12"] = "≥ " + coma((SOBRECARGA + 12) * 8 / 0.25 / 1000, 2) \
    + " ms"

# --- 2. Alcance: balance del enlace ------------------------------------------
PTX, SENS, MARGEN, F = 21.0, -98.4, 10.0, 2.437e9
C = 299_792_458
lam = C / F
balance = PTX - SENS - MARGEN
fspl1 = 20 * math.log10(4 * math.pi / lam)       # pérdidas a 1 m
R["ptx"] = "21 dBm"
R["sens"] = "−98,4 dBm"
R["margen"] = "10 dB"
R["balance"] = coma(balance, 1) + " dB"
R["fspl1"] = "≈ " + coma(fspl1, 1) + " dB"
R["lambda"] = "≈ " + coma(lam * 100, 1) + " cm"
d_libre = 10 ** ((balance - fspl1) / 20)
d_n3 = 10 ** ((balance - fspl1) / 30)
R["d_libre"] = "≈ " + coma(d_libre / 1000, 1) + " km"
R["d_n3"] = "≈ " + coma(d_n3, 0) + " m"
for nombre, ganancia in (("lr", 4.0),):
    R[f"d_libre_{nombre}"] = "≈ " + coma(
        10 ** ((balance + ganancia - fspl1) / 20) / 1000, 1) + " km"
    R[f"d_n3_{nombre}"] = "≈ " + coma(
        10 ** ((balance + ganancia - fspl1) / 30), 0) + " m"
    R[f"factor_libre_{nombre}"] = "≈ " + coma(10 ** (ganancia / 20), 2)
    R[f"factor_n3_{nombre}"] = "≈ " + coma(10 ** (ganancia / 30), 2)
# Primera zona de Fresnel a mitad de un enlace de 300 m y de 1 km
for d in (300, 1000):
    R[f"fresnel_{d}"] = "≈ " + coma(math.sqrt(lam * d / 4), 1) + " m"
# Pérdidas a 10 m y 100 m en espacio libre
for d in (10, 100):
    R[f"fspl_{d}"] = "≈ " + coma(fspl1 + 20 * math.log10(d), 0) + " dB"

# --- 3. Batería del sensor 44d ------------------------------------------------
datos = {v["variante"]: v for v in json.loads(VARIANTES.read_text(
    encoding="utf-8"))}
I_DS = datos["ESP32-C3"]["deep_sleep"]["valor"]  # µA
I_REG = 5.0                                       # µA, HIPÓTESIS
CAP, UTIL = 1000.0, 0.8
FASES = [                                         # (s, mA) HIPÓTESIS
    ("arranque y medida, CPU a 160 MHz", 0.040, 23.0),
    ("radio encendida esperando el ACK", 0.030, 84.0),
    ("transmisión (55 B a 1 Mbit/s)", tiempo_en_aire_us(12) / 1e6,
     335.0),
]
q_act = sum(t * i for _, t, i in FASES)          # mA·s
t_act = sum(t for _, t, _ in FASES)
R["ds_c3"] = f"{I_DS:g} µA"
R["ireg"] = f"{I_REG:g} µA"
for k, (nombre, t, i) in enumerate(FASES, 1):
    R[f"f{k}_t"] = coma(t * 1000, 2 if t < 0.01 else 0) + " ms"
    R[f"f{k}_i"] = coma(i, 0) + " mA"
    R[f"f{k}_q"] = coma(t * i, 3) + " mA·s"
R["q_act"] = coma(q_act, 2) + " mA·s"
R["t_act"] = coma(t_act * 1000, 0) + " ms"


def autonomia(periodo, q=q_act, t=t_act):
    i_media = (q + (I_DS + I_REG) / 1000 * (periodo - t)) / periodo
    return i_media, CAP * UTIL / i_media / 24     # mA, días


for per in (60, 300, 3600):
    im, dias = autonomia(per)
    R[f"i_media_{per}"] = "≈ " + coma(im * 1000, 1) + " µA"
    R[f"dias_{per}"] = "≈ " + coma(dias, 0) + " días"
    R[f"anios_{per}"] = "≈ " + coma(dias / 365, 1) + " años"
# Lo mismo por WiFi + MQTT, con la hipótesis del capítulo de bajo
# consumo: 1,5 s a 100 mA para conectar y publicar
q_wifi = 0.040 * 23.0 + 1.5 * 100.0
im_w, dias_w = autonomia(300, q_wifi, 0.040 + 1.5)
R["q_wifi"] = coma(q_wifi, 1) + " mA·s"
R["i_media_wifi_300"] = "≈ " + coma(im_w * 1000, 0) + " µA"
R["dias_wifi_300"] = "≈ " + coma(dias_w, 0) + " días"
R["ratio_wifi_espnow"] = "≈ " + coma(q_wifi / q_act, 0)
# Límite: periodo infinito, solo sueño + regulador
R["dias_limite"] = "≈ " + coma(CAP * UTIL / ((I_DS + I_REG) / 1000) / 24
                               / 365, 1) + " años"
# Fracción de la carga que se va durmiendo con periodo de 300 s
im300, _ = autonomia(300)
R["frac_sueno_300"] = "≈ " + coma(
    100 * (I_DS + I_REG) / 1000 * (300 - t_act) / (im300 * 300), 0) + " %"

# Autodescarga de la LiPo (HIPÓTESIS del capítulo de bajo consumo:
# 2 % al mes) como corriente equivalente: domina a periodos largos.
I_AUTO = 0.02 * CAP / (30 * 24)                   # mA
R["i_autodesc"] = "≈ " + coma(I_AUTO * 1000, 0) + " µA"
for per in (300, 3600):
    im, _ = autonomia(per)
    R[f"dias_{per}_auto"] = "≈ " + coma(CAP * UTIL / (im + I_AUTO) / 24,
                                        0) + " días"

# --- 4. Ejercicios -----------------------------------------------------------
# Ej. 3: tiempo en el aire de 100 B
R["e3_aire"] = coma(tiempo_en_aire_us(100), 0) + " µs"
# Ej. 6: 20 sensores cada 10 s con 12 B: ocupación del canal
ocup = 20 / 10 * (DIFS + BACKOFF + tiempo_en_aire_us(12) + SIFS + t_ack)
R["e6_ocupacion"] = "≈ " + coma(100 * ocup / 1e6, 2) + " %"
# Ej. 7: periodo 60 s con 2000 mAh
im60, _ = autonomia(60)
R["e7_dias"] = "≈ " + coma(2000 * UTIL / im60 / 24, 0) + " días"
# Ej. 9 (diseño): enlace de 150 m en exterior con LR y n = 2,5
d = 150
pl = fspl1 + 25 * math.log10(d)
R["e9_pl"] = "≈ " + coma(pl, 0) + " dB"
R["e9_margen_11b"] = "≈ " + coma(PTX - SENS - pl, 0) + " dB"
R["e9_margen_lr"] = "≈ " + coma(PTX - SENS + 4 - pl, 0) + " dB"

# Ej. 2: fracción de datos de la trama
for n in (12, 250):
    R[f"e2_frac_{n}"] = "≈ " + coma(100 * n / (SOBRECARGA + n), 0) + " %"
# Ej. 8: dos antenas de 5 dBi → +10 dB
R["e8_libre"] = "≈ " + coma(10 ** ((balance + 10 - fspl1) / 20) / 1000, 1) \
    + " km"
R["e8_n3"] = "≈ " + coma(10 ** ((balance + 10 - fspl1) / 30), 0) + " m"
R["e8_factor_libre"] = "≈ " + coma(10 ** (10 / 20), 2)
R["e8_factor_n3"] = "≈ " + coma(10 ** (10 / 30), 2)
# Ej. 9: Fresnel a 150 m
R["e9_fresnel"] = "≈ " + coma(math.sqrt(lam * 150 / 4), 1) + " m"
# Ej. 10: 12 B a 1 y a 11 Mbit/s con preámbulo largo
R["e10_1m"] = coma(tiempo_en_aire_us(12, 1.0), 0) + " µs"
R["e10_11m"] = coma(tiempo_en_aire_us(12, 11.0), 0) + " µs"
# Ej. 12: techo por autodescarga
R["e12_meses"] = "≈ " + coma(CAP * UTIL / (0.02 * CAP), 0) + " meses"
R["e12_anios"] = "≈ " + coma(CAP * UTIL / (0.02 * CAP) / 12, 1) + " años"

print(json.dumps(R, ensure_ascii=False))
