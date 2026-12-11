"""Capítulo 47 — Zigbee: canales frente a WiFi, tiempos de trama, alcance y batería.

Imprime un único JSON {clave: texto ya formateado} que el capítulo cita
con {=cap47.clave}.

Fuentes:
- Canales y capa física: IEEE Std 802.15.4-2006 (§6.1.2.1, tablas 1, 3,
  19, 20, 22, 85 y 86, ecuación 13 y figura E.1), resumidos en
  python/zigbee/radio.py. Comprobado con las hojas de datos ESP32-H2 v1.3
  (tabla 6-10) y ESP32-C6 v1.6 (tabla 6-16): 2405 ~ 2480 MHz, canales 11 a 26.
- Canales WiFi: 2407 + 5·n MHz; 802.11b con máscara de 22 MHz (figura E.1
  de 802.15.4); HT20 con 56 subportadoras de 312,5 kHz (capítulo 39).
- Capas de la trama: python/zigbee/trama.py (Zigbee Specification 05-3474-21
  y cabeceras ZCL de ZBOSS y esp-zigbee-lib del núcleo 3.3.13).
- Corrientes: ESP32-H2 v1.3, tabla 5-7 (802.15.4: TX a 20 dBm 140 mA, a 0 dBm
  36 mA; RX 25 mA) y tabla 5-8 (CPU a 96 MHz con relojes: 17 mA); ESP32-C6
  v1.6, tabla 5-9 (TX a 20 dBm 305 mA; RX 74 mA) y tabla 5-10 (CPU a 160 MHz
  con relojes: 38 mA). Deep sleep: investigacion/variantes.json.
- Sensibilidad a 250 kbit/s: H2 −102,5 dBm (tabla 6-12); C6 −104 dBm
  (tabla 6-18). Potencia máxima: 20 dBm (tablas 6-11 y 6-17).

HIPÓTESIS (a medir en placa): las duraciones de cada fase del sensor 47a;
el regulador de 5 µA, la batería de 1000 mAh al 80 % y la autodescarga del
2 % al mes, como en los capítulos de bajo consumo y ESP-NOW; antenas de
0 dBi, margen de 10 dB y exponente n = 3 en interior.
"""
import json
import math
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "python"))
from zigbee import radio, trama  # noqa: E402

VARIANTES = RAIZ.parent / "investigacion" / "variantes.json"
R = {}


def coma(x, dec=1):
    t = f"{x:,.{dec}f}".replace(",", " ").replace(".", ",")
    return t if abs(x) >= 10000 else t.replace(" ", "")


def lista(canales):
    c = [str(k) for k in canales]
    return "ninguno" if not c else c[0] if len(c) == 1 else ", ".join(c[:-1]) + " y " + c[-1]


# --- 1. Canales 802.15.4 frente a WiFi ---------------------------------------
R["f11"] = f"{radio.centro_15_4(11)} MHz"
R["f26"] = f"{radio.centro_15_4(26)} MHz"
R["f15"], R["f20"], R["f25"] = (f"{radio.centro_15_4(k)} MHz" for k in (15, 20, 25))
R["wifi1"], R["wifi6"], R["wifi11"], R["wifi13"] = (f"{radio.centro_wifi(n)} MHz" for n in (1, 6, 11, 13))
R["ancho_ht20"] = coma(radio.ANCHO_WIFI_HT20_MHZ, 1) + " MHz"
R["umbral_dsss"] = coma((radio.ANCHO_WIFI_DSSS_MHZ + 2) / 2, 0) + " MHz"
R["umbral_ht20"] = coma((radio.ANCHO_WIFI_HT20_MHZ + 2) / 2, 2) + " MHz"
for n in range(1, 14):
    R[f"pisa_{n}"] = lista(radio.pisados_por(n))
    R[f"pisa_ht_{n}"] = lista(radio.pisados_por(n, radio.ANCHO_WIFI_HT20_MHZ))
R["libres_1_6_11"] = lista(radio.libres([1, 6, 11]))
R["libres_1_6_11_ht"] = lista(radio.libres([1, 6, 11], radio.ANCHO_WIFI_HT20_MHZ))
R["libres_1_7_13"] = lista(radio.libres([1, 7, 13]))
R["libres_1_5_9_13"] = lista(radio.libres([1, 5, 9, 13]))
R["libres_6"] = lista(radio.libres([6]))
R["libres_6_ht"] = lista(radio.libres([6], radio.ANCHO_WIFI_HT20_MHZ))
# separación del canal 26 respecto al WiFi 11 y al 13
R["sep_26_11"] = f"{radio.centro_15_4(26) - radio.centro_wifi(11)} MHz"
R["sep_26_13"] = f"{radio.centro_15_4(26) - radio.centro_wifi(13)} MHz"

# --- 2. Capa física: símbolos, octetos y tramas -------------------------------
R["t_simbolo"] = coma(radio.SIMBOLO_US, 0) + " µs"
R["t_octeto"] = coma(radio.OCTETO_US, 0) + " µs"
R["chips_simbolo"] = "32"
R["t_max"] = coma(radio.tiempo_en_aire_us(127) / 1000, 3) + " ms"
R["t_ack"] = coma(radio.tiempo_en_aire_us(radio.ACK_PSDU), 0) + " µs"
R["backoff_medio"] = coma(radio.backoff_medio_us(), 0) + " µs"
R["t_cca"] = coma(radio.CCA_SIM * radio.SIMBOLO_US, 0) + " µs"
R["t_giro"] = coma(radio.TURNAROUND_SIM * radio.SIMBOLO_US, 0) + " µs"
R["espera_ack"] = coma(radio.espera_ack_us(), 0) + " µs"
R["t_lifs"] = coma(radio.LIFS_SIM * radio.SIMBOLO_US, 0) + " µs"

# Un informe de temperatura de 23,45 °C, capa a capa
zcl = trama.informe_zcl(0x2A, 0x0000, trama.TIPO_S16, trama.temperatura_a_zcl(23.45))
d = trama.desglose(zcl)
R["zcl_hex"] = " ".join(f"{b:02X}" for b in zcl)
R["zcl_octetos"] = f"{d.zcl} B"
R["psdu_informe"] = f"{d.psdu} B"
R["t_informe"] = coma(radio.tiempo_en_aire_us(d.psdu), 0) + " µs"
R["util_informe"] = "≈ " + coma(100 * 2 / (d.psdu + 6), 0) + " %"   # 2 B de valor entre todo lo que se emite
R["ciclo_informe"] = "≈ " + coma(radio.ciclo_unicast_us(d.psdu) / 1000, 2) + " ms"
R["valor_2345"] = f"0x{trama.temperatura_a_zcl(23.45):04X}"
R["max_aps"] = f"{trama.max_carga_aps()} B"
ciclo_max = radio.ciclo_unicast_us(127)
R["ciclo_max"] = "≈ " + coma(ciclo_max / 1000, 2) + " ms"
R["caudal_aps"] = "≈ " + coma(trama.max_carga_aps() * 8 / ciclo_max * 1000, 0) + " kbit/s"
R["eficiencia_aps"] = "≈ " + coma(100 * trama.max_carga_aps() * 8 / ciclo_max * 1e6 / 250e3, 0) + " %"

# --- 3. Alcance: balance del enlace -------------------------------------------
F = radio.centro_15_4(20) * 1e6
LAMBDA = 299_792_458 / F
FSPL1 = 20 * math.log10(4 * math.pi / LAMBDA)
MARGEN = 10.0
R["lambda"] = "≈ " + coma(LAMBDA * 100, 1) + " cm"
R["fspl1"] = "≈ " + coma(FSPL1, 1) + " dB"
for chip, ptx, sens in (("h2", 20.0, -102.5), ("c6", 20.0, -104.0), ("h2_0dbm", 0.0, -102.5)):
    bal = ptx - sens - MARGEN
    R[f"balance_{chip}"] = coma(bal, 1) + " dB"
    d_libre = 10 ** ((bal - FSPL1) / 20)
    d_n3 = 10 ** ((bal - FSPL1) / 30)
    R[f"d_libre_{chip}"] = "≈ " + (coma(d_libre / 1000, 1) + " km" if d_libre >= 1000 else coma(d_libre, 0) + " m")
    R[f"d_n3_{chip}"] = "≈ " + coma(d_n3, 0) + " m"

# --- 4. Batería del sensor dormido 47a ----------------------------------------
datos = {v["variante"]: v for v in json.loads(VARIANTES.read_text(encoding="utf-8"))}
I_REG = 5.0                       # µA, HIPÓTESIS
CAP, UTIL = 1000.0, 0.8
I_AUTO = 0.02 * CAP / (30 * 24)   # mA, autodescarga del 2 % al mes (HIPÓTESIS)
CHIPS = {                         # CPU con relojes, RX, TX a 20 dBm (mA), deep sleep (µA)
    "h2": (17.0, 25.0, 140.0, datos["ESP32-H2"]["deep_sleep"]["valor"]),
    "c6": (38.0, 74.0, 305.0, datos["ESP32-C6"]["deep_sleep"]["valor"]),
}
T_ARRANQUE = 0.3                  # s: arranque, AHT20 e inicio de la pila (HIPÓTESIS)
T_TX = 10 * radio.tiempo_en_aire_us(d.psdu) / 1e6   # 10 tramas del tamaño del informe (HIPÓTESIS)
ESCENARIOS = {"rapido": 1.0, "ejemplo": 5.0}        # s con la radio escuchando (HIPÓTESIS)
R["t_arranque"] = coma(T_ARRANQUE * 1000, 0) + " ms"
R["t_tx"] = coma(T_TX * 1000, 1) + " ms"
R["ireg"] = f"{I_REG:g} µA"
R["i_auto"] = "≈ " + coma(I_AUTO * 1000, 0) + " µA"


def carga_activa(chip, t_red):
    cpu, rx, tx, _ = CHIPS[chip]
    return T_ARRANQUE * cpu + t_red * rx + T_TX * tx, T_ARRANQUE + t_red + T_TX   # mA·s, s


def corriente_media(chip, t_red, periodo):
    q, t = carga_activa(chip, t_red)
    i_sueno = (CHIPS[chip][3] + I_REG) / 1000
    return (q + i_sueno * (periodo - t)) / periodo                                 # mA


for chip, (cpu, rx, tx, ds) in CHIPS.items():
    R[f"cpu_{chip}"] = coma(cpu, 0) + " mA"
    R[f"rx_{chip}"] = coma(rx, 0) + " mA"
    R[f"tx_{chip}"] = coma(tx, 0) + " mA"
    R[f"ds_{chip}"] = f"{ds:g} µA"
    for esc, t_red in ESCENARIOS.items():
        q, t = carga_activa(chip, t_red)
        R[f"q_{chip}_{esc}"] = coma(q, 1) + " mA·s"
        R[f"t_act_{chip}_{esc}"] = coma(t, 2) + " s"
        for per in (60, 300, 3600):
            im = corriente_media(chip, t_red, per)
            dias = CAP * UTIL / im / 24
            R[f"im_{chip}_{esc}_{per}"] = "≈ " + (coma(im, 2) + " mA" if im >= 1 else coma(im * 1000, 0) + " µA")
            R[f"dias_{chip}_{esc}_{per}"] = "≈ " + coma(dias, 0) + " días"
            dias_a = CAP * UTIL / (im + I_AUTO) / 24
            R[f"dias_auto_{chip}_{esc}_{per}"] = "≈ " + coma(dias_a, 0) + " días"
R["t_red_rapido"] = coma(ESCENARIOS["rapido"], 0) + " s"
R["t_red_ejemplo"] = coma(ESCENARIOS["ejemplo"], 0) + " s"
# Fracción de la carga activa que se va en la escucha (H2, escenario rápido)
t_esc = ESCENARIOS["rapido"]
q, _ = carga_activa("h2", t_esc)
R["frac_escucha_h2"] = "≈ " + coma(100 * t_esc * CHIPS["h2"][1] / q, 0) + " %"
# Límite: sin despertar nunca
R["dias_limite_h2"] = "≈ " + coma(CAP * UTIL / ((CHIPS["h2"][3] + I_REG) / 1000) / 24 / 365, 1) + " años"
# Dispositivo final dormido que no se apaga (light sleep, 85 µA del H2) y sondea al padre:
R["ls_h2"] = "85 µA"
R["dias_ls_h2"] = "≈ " + coma(CAP * UTIL / (0.085 + I_REG / 1000) / 24, 0) + " días"

# Ganancia de proceso del ensanchado: 2 Mchip/s frente a 250 kbit/s
R["chips_por_bit"] = coma(2e6 / 250e3, 0)
R["ganancia_proceso"] = "≈ " + coma(10 * math.log10(2e6 / 250e3), 0) + " dB"
R["sens_norma"] = "−85 dBm"
R["mejora_h2_norma"] = coma(-85 - (-102.5), 1) + " dB"

# --- 5. Ejercicios -----------------------------------------------------------
R["e1_f18"] = f"{radio.centro_15_4(18)} MHz"
R["e2_dist_15_1"] = f"{radio.centro_15_4(15) - radio.centro_wifi(1)} MHz"
R["e2_dist_15_6"] = f"{radio.centro_wifi(6) - radio.centro_15_4(15)} MHz"
R["e5_hex"] = " ".join(f"{b:02X}" for b in trama.informe_zcl(0x10, 0, trama.TIPO_S16, trama.temperatura_a_zcl(18.75)))
R["e6_hex"] = " ".join(f"{b:02X}" for b in trama.informe_zcl(0x11, 0, trama.TIPO_U16, 4730))
R["e6_psdu"] = f"{trama.desglose(trama.informe_zcl(0x11, 0, trama.TIPO_U16, 4730)).psdu} B"
R["e3_t50"] = coma(radio.tiempo_en_aire_us(50), 0) + " µs"
R["e4_bits"] = coma(radio.tiempo_en_aire_us(127) / 1000 * 250, 0)          # bits por trama máx. (kbit/s·ms)
R["e8_c6_300"] = R["dias_c6_rapido_300"]
R["e8_h2_300"] = R["dias_h2_rapido_300"]
im_e9 = corriente_media("h2", 2.0, 600)
R["e9_q"] = coma(carga_activa("h2", 2.0)[0], 1) + " mA·s"
R["e9_iauto"] = "≈ " + coma(0.02 * 2000 / 720 * 1000, 0) + " µA"
R["e9_im"] = "≈ " + coma(im_e9 * 1000, 0) + " µA"
R["e9_dias"] = "≈ " + coma(2000 * 0.8 / im_e9 / 24, 0) + " días"
R["e9_dias_auto"] = "≈ " + coma(2000 * 0.8 / (im_e9 + 0.02 * 2000 / 720) / 24, 0) + " días"
R["e10_libres_1_11"] = lista(radio.libres([1, 11]))

print(json.dumps(R, ensure_ascii=False, indent=1))
