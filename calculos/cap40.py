"""Capítulo 40 — WiFi avanzado: caudal, NAT, FTM y modo promiscuo.

Imprime un único JSON {clave: texto ya formateado} que el capítulo
cita con {=cap40.clave}.

Fuentes de los datos de entrada:
- sdkconfig.h del núcleo 3.3.13 (ESP32): CONFIG_LWIP_TCP_WND_DEFAULT
  5760, CONFIG_LWIP_TCP_SND_BUF_DEFAULT 5744, CONFIG_LWIP_TCP_MSS 1436.
- ESP-IDF v5.5, «Wi-Fi Driver», tablas de caudal con iperf (ESP32 y
  ESP32-C6, «Air In Lab» y «Shield-box»).
- Parámetros de la capa OFDM de 2,4 GHz (SIFS 16 µs, ranura 9 µs,
  CWmin 15, preámbulo 20 µs): HIPÓTESIS de este cálculo, tomadas de
  IEEE Std 802.11; compruébalas en la norma antes de usarlas fuera
  del libro.
"""
import json
import math

C = 299_792_458.0
out = {}


def coma(x, dec=1):
    return f"{x:.{dec}f}".replace(".", ",")


# --- Límite de la ventana TCP ---------------------------------------
VENTANA = 5760                        # bytes (sdkconfig 3.3.13)
out["ventana"] = f"{VENTANA} B"
for rtt_ms in (2, 5, 10):
    mbit = VENTANA * 8 / (rtt_ms / 1000) / 1e6
    out[f"ventana_rtt{rtt_ms}"] = f"≈ {coma(mbit, 1)} Mbit/s"
# Ventana que hace falta para 20 Mbit/s con RTT de 5 ms (BDP)
out["bdp_20_5"] = f"{20e6 * 0.005 / 8:.0f} B"
out["mss"] = "1436 B"
out["carga_udp_max"] = f"{1500 - 20 - 8} B"

# --- Modelo de la capa MAC ---------------------------------------------
SIFS, RANURA, CWMIN, PREAMB = 16e-6, 9e-6, 15, 20e-6
DIFS = SIFS + 2 * RANURA
BACKOFF = CWMIN / 2 * RANURA
CAB_MAC = 36                          # cabecera MAC + FCS (bytes)
CAB_IP_TCP = 40


def simbolos(bits, bits_por_simbolo, dur):
    return math.ceil((16 + 6 + bits) / bits_por_simbolo) * dur


def caudal_sin_agregar(tasa_mbit, ack_mbit=24):
    """Una trama de 1500 B, su ACK y la contienda; TCP sin sus ACK."""
    datos = PREAMB + simbolos((1500 + CAB_MAC) * 8,
                              tasa_mbit * 4, 4e-6)
    ack = PREAMB + simbolos(14 * 8, ack_mbit * 4, 4e-6)
    t = DIFS + BACKOFF + datos + SIFS + ack
    return (1500 - CAB_IP_TCP) * 8 / t / 1e6, t


def caudal_agregado(tasa_mbit, n, preamb_ht=36e-6, simbolo=3.6e-6):
    """A-MPDU de n tramas de 1500 B y un Block Ack (32 B a 24 Mbit/s)."""
    bits = n * (1500 + CAB_MAC + 4) * 8
    datos = preamb_ht + math.ceil(bits / (tasa_mbit * 1e6 * simbolo)) \
        * simbolo
    back = PREAMB + simbolos(32 * 8, 24 * 4, 4e-6)
    t = DIFS + BACKOFF + datos + SIFS + back
    return n * (1500 - CAB_IP_TCP) * 8 / t / 1e6


g54, t54 = caudal_sin_agregar(54)
out["difs"] = f"{coma(DIFS * 1e6, 0)} µs"
out["backoff_medio"] = f"{coma(BACKOFF * 1e6, 1)} µs"
out["t_trama_54"] = f"≈ {coma(t54 * 1e6, 0)} µs"
out["mac_g54"] = f"≈ {coma(g54, 1)} Mbit/s"
out["ef_g54"] = f"≈ {g54 / 54 * 100:.0f} %"
ht = caudal_agregado(72.2, 1)   # una sola trama por acceso
out["mac_ht_sin"] = f"≈ {coma(ht, 1)} Mbit/s"
for n in (8, 16, 32):
    out[f"mac_ht_ampdu{n}"] = f"≈ {coma(caudal_agregado(72.2, n), 1)} Mbit/s"
# Medidas de Espressif (ESP-IDF v5.5) con iperf
out["esp32_tcp_rx_caja"] = "65 Mbit/s"
out["esp32_tcp_rx_aire"] = "20 Mbit/s"
out["c6_tcp_rx_caja"] = "46 Mbit/s"
out["c6_tcp_rx_aire"] = "20 Mbit/s"

# --- Tiempo en el aire --------------------------------------------------
for tasa in (1, 6, 54, 65):
    out[f"aire_1500_{tasa}"] = f"≈ {coma(1500 * 8 / tasa / 1000, 2)} ms" \
        if tasa < 10 else f"≈ {coma(1500 * 8 / tasa, 0)} µs"
# 10 difusiones/s de 1400 B a 1 Mbit/s: fracción del canal ocupada
out["ocup_bcast"] = f"≈ {10 * 1400 * 8 / 1e6 * 100:.0f} %"

# --- Repetidor (AP+STA en un solo canal) -------------------------------
out["napt_mitad"] = "la mitad"
for base in (20,):
    out[f"napt_{base}"] = f"≈ {coma(base / 2, 0)} Mbit/s"

# --- Multicast: IP -> MAC (23 bits bajos tras 01:00:5e) -----------------
ip = [239, 10, 0, 1]
mac = [0x01, 0x00, 0x5E, ip[1] & 0x7F, ip[2], ip[3]]
out["mac_grupo"] = ":".join(f"{b:02x}" for b in mac)
out["grupos_por_mac"] = f"{2 ** 5}"

# --- FTM -----------------------------------------------------------------
out["d_por_ns"] = f"≈ {coma(C * 1e-9 / 2 * 100, 0)} cm"
out["rtt_3m"] = f"≈ {coma(2 * 3 / C * 1e9, 0)} ns"
out["rtt_10m"] = f"≈ {coma(2 * 10 / C * 1e9, 0)} ns"
# Si una marca de tiempo tuviera la resolución de un reloj de 80 MHz
# (supuesto del ejercicio; la hoja de datos no la da)
out["res_80mhz"] = f"{coma(1 / 80e6 * 1e9, 1)} ns"
out["res_80mhz_d"] = f"≈ {coma(C / 80e6 / 2, 2)} m"
for n in (16, 64):
    out[f"sigma_n{n}"] = f"{coma(1 / math.sqrt(n), 2)}"
# Desviación de 0,6 m con 20 medidas -> error de la media
out["error_media_20"] = f"≈ {coma(0.6 / math.sqrt(20), 2)} m"

# --- Modo promiscuo: huellas -----------------------------------------
# Probabilidad de que dos de k dispositivos compartan huella de 32 bits
for k in (50, 200):
    p = 1 - math.exp(-k * (k - 1) / 2 / 2 ** 32)
    mant, exp = f"{p:.0e}".split("e")
    sup = str.maketrans("-0123456789", "⁻⁰¹²³⁴⁵⁶⁷⁸⁹")
    out[f"colision_{k}"] = f"≈ {mant} · 10{str(int(exp)).translate(sup)}"
out["huecos"] = "256"

# --- Dos núcleos ---------------------------------------------------------
out["periodo_control"] = "1000 µs"
out["tick"] = "1 ms"
out["vuelta_seq"] = f"≈ {coma(2 ** 32 / 1000 / 86400, 1)} días"
out["rtt_1m"] = f"≈ {coma(2 * 1 / C * 1e9, 1)} ns"

# --- Soluciones de los ejercicios -------------------------------------
out["e1_rtt8"] = f"{coma(VENTANA * 8 / 0.008 / 1e6, 2)} Mbit/s"
out["e1_w30"] = f"{30e6 * 0.004 / 8:.0f} B"
ip2 = [239, 130, 0, 5]
out["e2_mac"] = ":".join(f"{b:02x}" for b in
                         [0x01, 0x00, 0x5E, ip2[1] & 0x7F, ip2[2], ip2[3]])
out["e2_otra"] = f"239.{ip2[1] & 0x7F}.0.5"
for nombre, periodo in (("5hz", 0.2), ("2s", 2.0)):
    frac = 10 * (1 / periodo) * 250 * 8 / 1e6
    out[f"e3_{nombre}"] = f"{frac * 100:.0f} %"
rtt_vuelo = 2 / C * 1e9
rtt_corr = 87 - 60 + rtt_vuelo
out["e5_rtt"] = f"≈ {coma(rtt_corr, 1)} ns"
out["e5_d"] = f"≈ {coma(C * rtt_corr * 1e-9 / 2, 2)} m"
out["e5_err"] = f"≈ {coma(C * 2e-9 / 2, 2)} m"
out["e6_n"] = f"{math.ceil((1.2 / 0.2) ** 2)}"
out["e8_uno"] = f"{24 / 2:.0f} Mbit/s"
out["e8_dos"] = f"{24 / 3:.0f} Mbit/s"
envios = 10 * 10
out["e12_uni"] = f"≈ {coma(envios * 150 * 8 / 24e6 * 1000, 0)} ms/s ({envios * 150 * 8 / 24e6 * 100:.1f} %)".replace(".", ",")
out["e12_bcast"] = f"≈ {envios * 150 * 8 / 1e6 * 1000:.0f} ms/s ({envios * 150 * 8 / 1e6 * 100:.0f} %)"
out["e12_tcp"] = f"≈ {coma(envios * 200 * 8 / 24e6 * 1000, 1)} ms/s ({envios * 200 * 8 / 24e6 * 100:.2f} %)".replace(".", ",")
print(json.dumps(out, ensure_ascii=False))
