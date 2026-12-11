"""Capítulo 49 — Thread.

Imprime un único JSON {clave: texto ya formateado} que el capítulo
cita con {=cap49.clave}.

Hipótesis y fuentes:
- IEEE 802.15.4-2006 (O-QPSK, 2450 MHz): canal k en 2405 + 5·(k-11)
  MHz (§6.1.2.1), 250 kbit/s y 62,5 ksímbolos/s (§6.5.3.2), PPDU con
  preámbulo 4 B + SFD 1 B + PHR 1 B (§6.3), aMaxPHYPacketSize = 127 y
  aTurnaroundTime = 12 símbolos (tabla de constantes PHY), ACK
  inmediato de 5 B (§7.2.2.3).
- RFC 4944 §1: 25 B de cabecera MAC máxima y 21 B de seguridad
  AES-CCM-128 -> 81 B; IPv6 40 B; UDP 8 B. RFC 4944 §5.3: FRAG1 4 B,
  FRAGN 5 B, desplazamiento en unidades de 8 B.
- Vectores de compresión: tests/unit/test_lowpan.cpp de OpenThread
  (los descomprime python/thread/sixlowpan.py).
- openthread.io, Thread Primer: 32 routers como máximo, 511 hijos por
  router; RLOC16 = Router ID (6 bits) << 10 | Child ID (9 bits).
- sdkconfig de arduino-esp32-libs 3.3.13 (esp32h2 y esp32c6):
  CONFIG_OPENTHREAD_MLE_MAX_CHILDREN=10.
- Corrientes: ESP32-H2 Datasheet v1.3, tablas 5-7 (802.15.4: TX a
  0 dBm 36 mA, RX 25 mA), 5-8 (modem-sleep, 96 MHz, CPU en reposo,
  relojes de periféricos apagados 6 mA; CPU funcionando 10 mA) y 5-9
  (light-sleep 85 µA; deep-sleep 7 µA). ESP32-C6 Datasheet v1.6,
  tablas 5-9 (802.15.4: TX 0 dBm 119 mA, RX 74 mA), 5-7 (WiFi RX HT20
  78 mA), 5-8 (BLE RX 71 mA) y 5-11 (light-sleep 180 µA).
- Nodo dormido (hipótesis, pendiente de medir en placa): batería de
  1000 mAh útiles; cada sondeo despierta 4 ms la CPU (10 mA), emite
  1 ms (36 mA) y escucha 3 ms (25 mA); cada envío de datos, 10 ms de
  CPU, 2 ms de TX y 5 ms de RX. Las fases se suman sin solaparlas:
  es una cota pesimista.
"""
import json
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "python"))

from thread.sixlowpan import ahorro, descomprimir  # noqa: E402


def coma(x, dec=1):
    return f"{x:.{dec}f}".replace(".", ",")


def miles(x):
    return f"{x:,.0f}".replace(",", " ")


out = {}

# --- Radio 802.15.4 ---
for k in (11, 15, 20, 25, 26):
    out[f"canal{k}"] = f"{2405 + 5 * (k - 11)} MHz"
t_byte = 8 / 250e3                       # s por octeto
t_sim = 1 / 62.5e3                       # s por símbolo
out["t_byte"] = f"{coma(t_byte * 1e6, 0)} µs"
out["t_simbolo"] = f"{coma(t_sim * 1e6, 0)} µs"
out["bits_simbolo"] = str(round(250e3 / 62.5e3))
t_max = (127 + 6) * t_byte
out["t_trama_max"] = f"≈ {coma(t_max * 1e3, 2)} ms"
t_ack = (5 + 6) * t_byte
out["t_ack"] = f"{coma(t_ack * 1e6, 0)} µs"
t_turn = 12 * t_sim
out["t_turn"] = f"{coma(t_turn * 1e6, 0)} µs"

# --- Presupuesto de la trama (RFC 4944 §1) ---
mac = 127 - 25
seg = mac - 21
out["mac_util"] = f"{mac} B"
out["con_seguridad"] = f"{seg} B"
out["tras_ipv6"] = f"{seg - 40} B"
out["tras_udp"] = f"{seg - 48} B"

# --- Ejemplos de compresión (vectores de OpenThread) ---
MAC_O = bytes.fromhex("00005eef10221100")
MAC_D = bytes.fromhex("00005eef10aabbcc")
CTX = {0: bytes.fromhex("fd00cafeface1234")}
carga = bytes(8)
r_udp = descomprimir(bytes.fromhex("7e33f30fface") + carga, MAC_O,
                     MAC_D)
sin, con = ahorro(r_udp)
out["udp_sin"] = f"{sin} B"
out["udp_con"] = f"{con} B"
out["udp_ratio"] = f"{coma(con / sin * 100, 1)} %"
out["udp_ganados"] = f"{sin - con} B"
out["app_con_iphc"] = f"{seg - con} B"
r_ml = descomprimir(bytes.fromhex("7a773a") + carga,
                    bytes.fromhex("0000"), bytes.fromhex("c003"), CTX)
out["ml_con"] = f"{ahorro(r_ml)[1]} B"
r_in = descomprimir(bytes.fromhex("7e33f016331634beef") + carga,
                    MAC_O, MAC_D)
out["coap_con"] = f"{ahorro(r_in)[1]} B"

# --- Fragmentación de un paquete de 1280 B (RFC 4944 §5.3) ---
# Primer fragmento: FRAG1 + cabeceras comprimidas (6 B por 48 B) y
# datos; los demás: FRAGN. Los datos de cada fragmento salvo el
# último son múltiplo de 8 B (el desplazamiento va en octetos de 8).
P = seg
primero = (P - 4 - con) // 8 * 8                 # datos tras cabeceras
cubierto = sin + primero
siguiente = (P - 5) // 8 * 8
resto = 1280 - cubierto
n_frag = 1 + math.ceil(resto / siguiente)
out["frag_primero"] = f"{primero} B"
out["frag_siguiente"] = f"{siguiente} B"
out["frag_n"] = str(n_frag)
t_1280 = n_frag * (t_max + t_turn + t_ack)
out["t_1280"] = f"≈ {coma(t_1280 * 1e3, 0)} ms"
out["caudal_max"] = f"≈ {coma(1280 * 8 / t_1280 / 1e3, 0)} kbit/s"

# --- Direcciones ---
out["rloc16_ej"] = f"0x{(1 << 10) | 1:04x}"
out["rloc16_router"] = f"0x{(5 << 10):04x}"
out["hijos_max"] = str(2 ** 9 - 1)
out["router_ids"] = str(2 ** 6)
out["nodos_teoricos"] = miles(32 * (2 ** 9 - 1) + 32)
out["nodos_esp"] = miles(32 * 10 + 32)

# --- Nodo dormido con ESP32-H2 ---
C = 1000.0                                   # mAh útiles (hipótesis)
q_sondeo = 4 * 10 + 1 * 36 + 3 * 25          # µC (mA·ms)
q_envio = 10 * 10 + 2 * 36 + 5 * 25          # µC
out["q_sondeo"] = f"{q_sondeo} µC"
out["q_envio"] = f"{q_envio} µC"


def media_ua(base_ua, sondeo_s, envio_s=60):
    return base_ua + q_sondeo / sondeo_s + q_envio / envio_s


def dias(i_ua):
    return C / (i_ua / 1000) / 24


# A: Arduino precompilado, sin light sleep: CPU en reposo a 96 MHz
i_a = media_ua(6000, 5)
out["i_arduino"] = f"≈ {coma(i_a / 1000, 1)} mA"
out["d_arduino"] = f"≈ {coma(dias(i_a), 0)} días"
# B: ESP-IDF con gestión de energía: light sleep de 85 µA
for s in (5, 30):
    i_b = media_ua(85, s)
    out[f"i_ls_{s}"] = f"≈ {coma(i_b, 0)} µA"
    out[f"d_ls_{s}"] = f"≈ {coma(dias(i_b), 0)} días"
    out[f"a_ls_{s}"] = f"≈ {coma(dias(i_b) / 365, 1)} años"
out["sondeo_parte_5"] = f"≈ {coma(q_sondeo / 5, 0)} µA"
# C6 en las mismas condiciones (light sleep de 180 µA, radio más cara)
q_s_c6 = 4 * 10 + 1 * 119 + 3 * 74
q_e_c6 = 10 * 10 + 2 * 119 + 5 * 74
i_c6 = 180 + q_s_c6 / 5 + q_e_c6 / 60
out["i_c6_ls_5"] = f"≈ {coma(i_c6, 0)} µA"
out["d_c6_ls_5"] = f"≈ {coma(dias(i_c6), 0)} días"

# --- Ejercicios ---
out["e_canal22"] = f"{2405 + 5 * (22 - 11)} MHz"
out["e_rloc_3_7"] = f"0x{(3 << 10) | 7:04x}"
out["e_rloc_c02"] = f"Router ID {0x0c02 >> 10}, Child ID {0x0c02 & 0x1ff}"
i_e = media_ua(85, 10, 300)
out["e_sed_10_300"] = f"≈ {coma(i_e, 0)} µA"
out["e_sed_dias"] = f"≈ {coma(dias(i_e), 0)} días"
t60 = (60 + 6) * t_byte
out["e_t_60"] = f"≈ {coma(t60 * 1e3, 3)} ms"
out["e_tramas_s"] = f"≈ {coma(1 / t60, 0)}"
for canal in (15, 20):
    out[f"e_canal{canal}"] = f"{2405 + 5 * (canal - 11)} MHz"
resto400 = 400 - cubierto
out["e_frag400"] = str(1 + math.ceil(resto400 / siguiente))
out["e_resto400"] = f"{resto400} B"
out["e_sueno_pct"] = f"≈ {coma(85 / i_e * 100, 0)} %"
out["e_rloc_ml"] = "fd11:22::ff:fe00:c02"

# --- Tamaño de los programas (evidencia-compilacion.json) ---
evid = Path(__file__).resolve().parent.parent.parent / \
    "evidencia-compilacion.json"
tam = []
if evid.exists():
    tam = [r["flash"] for r in json.loads(evid.read_text())["resultados"]
           if r["proyecto"].startswith("49") and r.get("flash")]
if tam:
    usado = max(f[0] for f in tam)
    total = tam[0][1]
    out["flash_max"] = f"{coma(usado / 2**20, 2)} MiB"
    out["particion"] = f"{coma(total / 2**20, 2)} MiB"
    out["flash_pct"] = f"{coma(usado / total * 100, 0)} %"
else:
    for k in ("flash_max", "particion", "flash_pct"):
        out[k] = "(pendiente de compilar)"

print(json.dumps(out, ensure_ascii=False, indent=1))
