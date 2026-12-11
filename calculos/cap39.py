"""Capítulo 39 — WiFi: fundamentos y conexión.

Imprime un único JSON {clave: texto ya formateado} que el capítulo
cita con {=cap39.clave}.

Fuentes de los datos de entrada:
- Hoja de datos ESP32 v5.3, tablas 4-2, 5-4 y 5-6 (corrientes, potencia
  de transmisión y sensibilidad); ESP32-C6 v1.6, tablas 5-7, 5-10 y
  5-11.
- ESP-IDF v5.5, «Low Power Mode in Wi-Fi Scenarios» (corrientes medias
  medidas por Espressif con DTIM 1, 3 y 10, en caja apantallada).
- Canales: centro en 2407 + 5·n MHz (n = 1…13) y 2484 MHz (n = 14);
  rango de 2412–2484 MHz de la hoja de datos.
Hipótesis de cada cálculo: en los comentarios.
"""
import json
import math

C = 299_792_458.0                      # velocidad de la luz (m/s)
K_BOLTZMANN = 1.380649e-23
out = {}


def coma(x, dec=1):
    return f"{x:.{dec}f}".replace(".", ",")


def miles(x):
    return f"{x:,.0f}".replace(",", " ")


def centro(n):
    return 2484 if n == 14 else 2407 + 5 * n


# --- Canales -------------------------------------------------------
for n in (1, 6, 11, 13, 14):
    out[f"f_c{n}"] = f"{centro(n)} MHz"
out["sep_1_6"] = f"{centro(6) - centro(1)} MHz"
# Ocupación OFDM: 52 subportadoras (802.11a/g) o 56 (HT20) separadas
# 20 MHz / 64 = 312,5 kHz.
df = 20e6 / 64
out["subportadora"] = f"{coma(df / 1e3)} kHz"
out["bw_ofdm"] = f"{coma(52 * df / 1e6, 2)} MHz"
out["bw_ht20"] = f"{coma(56 * df / 1e6, 1)} MHz"


# Solape de dos canales modelados como rectángulos de anchura B.
def solape(delta, b):
    return max(0.0, 1 - delta / b)


for d in (1, 2, 3, 4, 5):
    out[f"sol_dsss_{d}"] = f"{solape(5 * d, 22) * 100:.0f} %"
    out[f"sol_ofdm_{d}"] = f"{solape(5 * d, 52 * df / 1e6) * 100:.0f} %"
# Canales que caben sin solape en 2401–2483 MHz con 22 MHz y 16,25 MHz
out["libres_dsss"] = "3 (1, 6 y 11)"
out["libres_ofdm_eu"] = "4 (1, 5, 9 y 13)"


# --- Velocidad de enlace (capa física) --------------------------------
def tasa(subport, bits, codigo, simbolo_us):
    return subport * bits * codigo / simbolo_us   # Mbit/s


out["r_g54"] = f"{coma(tasa(48, 6, 3 / 4, 4.0), 0)} Mbit/s"
out["r_ht20_lgi"] = f"{coma(tasa(52, 6, 5 / 6, 4.0), 0)} Mbit/s"
out["r_ht20_sgi"] = f"≈ {coma(tasa(52, 6, 5 / 6, 3.6), 1)} Mbit/s"
out["r_ht40_sgi"] = f"{coma(tasa(108, 6, 5 / 6, 3.6), 0)} Mbit/s"
out["r_he20_mcs9"] = f"≈ {coma(tasa(234, 8, 5 / 6, 13.6), 1)} Mbit/s"
out["r_he20_mcs7"] = f"≈ {coma(tasa(234, 6, 5 / 6, 13.6), 1)} Mbit/s"

# --- Ruido, RSSI y SNR -------------------------------------------------
# Ruido térmico kTB a 290 K.
ktb20 = 10 * math.log10(K_BOLTZMANN * 290 * 20e6 / 1e-3)
out["ktb_hz"] = f"{coma(10 * math.log10(K_BOLTZMANN * 290 / 1e-3), 0)} dBm/Hz"
out["ktb20"] = f"≈ {coma(ktb20, 0)} dBm"
# Margen de la sensibilidad sobre kTB = figura de ruido + SNR exigida
for clave, sens in (("mcs7", -73), ("b1", -98), ("mcs0", -93)):
    b = 22e6 if clave == "b1" else 20e6
    ktb = 10 * math.log10(K_BOLTZMANN * 290 * b / 1e-3)
    out[f"margen_{clave}"] = f"≈ {coma(sens - ktb, 0)} dB"
# Ejemplo: RSSI −65 dBm con suelo de ruido −95 dBm
out["snr_ej"] = f"{-65 - (-95)} dB"
# Relación lineal de 3 dB y 10 dB
out["db3"] = f"≈ {coma(10 ** 0.3, 2)}"

# --- Alcance -----------------------------------------------------------
f = centro(6) * 1e6
lam = C / f
out["lambda"] = f"≈ {coma(lam * 100, 1)} cm"
out["cuarto_onda"] = f"≈ {coma(lam / 4 * 100, 1)} cm"
fspl1 = 20 * math.log10(4 * math.pi * 1 / lam)
out["fspl_1m"] = f"≈ {coma(fspl1, 1)} dB"
for d in (10, 100):
    out[f"fspl_{d}m"] = f"≈ {coma(fspl1 + 20 * math.log10(d), 1)} dB"
# Balance: antenas de 0 dBi (hipótesis), sin margen y con 10 dB.
casos = {"b1": (19.5, -98), "mcs7": (13, -73)}
for clave, (ptx, sens) in casos.items():
    presup = ptx - sens
    out[f"pres_{clave}"] = f"{coma(presup, 1)} dB"
    for n_exp, nombre in ((2, "libre"), (3, "n3")):
        for margen in (0, 10):
            d = 10 ** ((presup - margen - fspl1) / (10 * n_exp))
            txt = f"≈ {coma(d / 1000, 1)} km" if d >= 1000 \
                else f"≈ {d:.0f} m"
            out[f"d_{clave}_{nombre}_m{margen}"] = txt
# Primera zona de Fresnel en el centro de un vano de 100 m
out["fresnel_100"] = f"≈ {coma(math.sqrt(lam * 50 * 50 / 100), 2)} m"
out["fresnel_20"] = f"≈ {coma(math.sqrt(lam * 10 * 10 / 20), 2)} m"
# Potencia: 19,5 dBm y el límite legal de 20 dBm (100 mW p.i.r.e.)
out["mw_195"] = f"≈ {coma(10 ** (19.5 / 10), 0)} mW"
out["dbm_100mw"] = f"{coma(10 * math.log10(100), 0)} dBm"

# --- Reconexión con espera exponencial ----------------------------------
espera, total, pasos = 500, 0, []
while espera < 60000:
    pasos.append(espera)
    total += espera
    espera *= 2
out["pasos_hasta_techo"] = f"{len(pasos)}"
out["espera_acum"] = f"≈ {coma(total / 1000, 1)} s"
out["intentos_hora_techo"] = f"{3600 // 60}"
out["intentos_hora_fijo"] = f"{miles(3600 / 0.5)}"

# --- Ahorro de energía --------------------------------------------------
TU = 1024e-6
baliza = 100 * TU
out["tu"] = "1024 µs"
out["baliza"] = f"{coma(baliza * 1000, 1)} ms"
for dtim in (1, 3, 10):
    out[f"periodo_dtim{dtim}"] = f"{coma(dtim * baliza * 1000, 1)} ms" \
        if dtim * baliza < 1 else f"{coma(dtim * baliza, 3)} s"
# Modelo: duerme a I_s y despierta t_d a I_rx en cada DTIM.
# Hipótesis C6: I_s = 35 µA (tabla 5-11, todo apagado), I_rx = 78 mA
# (tabla 5-7), t_d = 1,5 ms por baliza (supuesto; ajústalo midiendo).
I_S, I_RX, T_D = 0.035, 78.0, 1.5e-3
espressif_c6 = {1: 0.919, 3: 0.368, 10: 0.172}
espressif_esp32 = {1: 3.34, 3: 2.33, 10: 2.19}
for dtim in (1, 3, 10):
    t = dtim * baliza
    i = I_S + (I_RX - I_S) * T_D / t
    out[f"modelo_c6_dtim{dtim}"] = f"≈ {coma(i, 2)} mA"
    out[f"esp_c6_dtim{dtim}"] = f"{coma(espressif_c6[dtim], 3)} mA"
    out[f"esp_32_dtim{dtim}"] = f"{coma(espressif_esp32[dtim], 2)} mA"
# Tiempo despierta que explicaría la medida de Espressif con DTIM 10
t_ajuste = (espressif_c6[10] - I_S) / (I_RX - I_S) * 10 * baliza
out["t_ajuste_dtim10"] = f"≈ {coma(t_ajuste * 1000, 1)} ms"
# TWT: despertar cada 10000·2^10 µs, 32·256 µs despierta (hipótesis:
# a I_rx todo ese tiempo, que es el peor caso).
twt_t = 10000 * 2 ** 10 * 1e-6
twt_d = 32 * 256e-6
i_twt = I_S + (I_RX - I_S) * twt_d / twt_t
out["twt_intervalo"] = f"≈ {coma(twt_t, 2)} s"
out["twt_despierta"] = f"≈ {coma(twt_d * 1000, 1)} ms"
out["twt_media"] = f"≈ {coma(i_twt * 1000, 0)} µA"
# Autonomía con 2000 mAh (hipótesis: regulador ideal, batería entera)
BAT = 2000.0
autos = {"modem": 27.08, "dtim3": espressif_c6[3],
         "dtim10": espressif_c6[10], "twt": i_twt}
for clave, i in autos.items():
    h = BAT / i
    out[f"auto_{clave}"] = f"≈ {coma(h, 0)} h" if h < 24 * 7 \
        else f"≈ {coma(h / 24, 0)} días"
# Picos de corriente: TX 802.11b a 19,5 dBm (ESP32) y a 21 dBm (C6)
out["pico_esp32"] = "240 mA"
out["pico_c6"] = "354 mA"
# --- Soluciones de los ejercicios -------------------------------------
out["e1_f3"] = f"{centro(3)} MHz"
out["e1_sep"] = f"{centro(6) - centro(3)} MHz"
out["e1_dsss"] = f"{solape(15, 22) * 100:.0f} %"
out["e1_ofdm"] = f"{solape(15, 16.25) * 100:.0f} %"
p_pw = 10 ** (-67 / 10) * 1e-3 / 1e-12
out["e2_pw"] = f"≈ {p_pw:.0f} pW"
out["e2_snr"] = f"{-67 - (-92)} dB"
out["e2_margen"] = f"{-67 - (-73)} dB"
esperas = [min(1 * 2 ** k, 32) for k in range(8)]
out["e4_esperas"] = ", ".join(str(e) for e in esperas) + " s"
out["e4_total"] = f"{sum(esperas)} s"
out["e4_hora"] = f"{3600 // 32}"
lam1 = C / (centro(1) * 1e6)
f1 = 20 * math.log10(4 * math.pi / lam1)
out["e6_fspl1"] = f"≈ {coma(f1, 1)} dB"
out["e6_fspl50"] = f"≈ {coma(f1 + 20 * math.log10(50), 1)} dB"
out["e6_d0"] = f"≈ {10 ** ((90 - f1) / 30):.0f} m"
out["e6_d10"] = f"≈ {10 ** ((80 - f1) / 30):.0f} m"
out["e7_r100"] = f"≈ {coma(math.sqrt(lam * 100 * 100 / 200), 2)} m"
out["e7_r10"] = f"≈ {coma(math.sqrt(lam * 10 * 190 / 200), 2)} m"
t5 = 5 * baliza
i5 = I_S + (I_RX - I_S) * 2e-3 / t5
out["e8_t"] = f"{coma(t5 * 1000, 0)} ms"
out["e8_i"] = f"≈ {coma(i5, 2)} mA"
out["e8_auto"] = f"≈ {1000 / i5 / 24:.0f} días"
ia = (2 * 100 + 298 * 0.007) / 300
ib = 0.172 + 0.05 * 100 / 300
out["e12_ia"] = f"≈ {coma(ia, 3)} mA"
out["e12_ib"] = f"≈ {coma(ib, 3)} mA"
out["e12_da"] = f"≈ {2500 / ia / 24:.0f} días"
out["e12_db"] = f"≈ {2500 / ib / 24:.0f} días"
out["e12_carga_a"] = f"{coma(2 * 100, 0)} mA·s"
out["e12_t_iguales"] = f"≈ {coma((ib - 0.007) * 300 / 100, 2)} s"
out = {k: v.replace("-", "−") for k, v in out.items()}   # signo menos
print(json.dumps(out, ensure_ascii=False))
