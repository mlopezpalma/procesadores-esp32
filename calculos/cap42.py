"""Capítulo 42 — MQTT: tamaños de paquete, longitud variable y keep alive.

Imprime un único JSON {clave: texto ya formateado} que el capítulo
cita con {=cap42.clave}.

Fuentes e hipótesis:
- Cabecera fija y longitud restante: OASIS MQTT 3.1.1, §2.2 (de 1 a
  4 bytes, 7 bits útiles por byte; máximo 268 435 455).
- Keep alive: el broker corta si no oye nada en 1,5 × keep alive
  (§3.1.2.10); el máximo es 65 535 s (campo de 16 bits).
- Los tamaños se calculan con el codificador del libro
  (python/mqtt/paquetes.py), no a mano.
- TCP/IP: 20 B de cabecera IPv4 + 20 B de TCP sin opciones por
  segmento (RFC 791 y RFC 9293). HIPÓTESIS: un paquete MQTT por
  segmento y ningún ACK TCP adicional.
- TLS 1.2 con AES-GCM: 5 B de cabecera de registro (RFC 5246, §6.2)
  + 8 B de nonce explícito + 16 B de etiqueta (RFC 5288, §3).
- PubSubClient 2.8: búfer de 256 B que incluye 5 B reservados para la
  cabecera fija (MQTT_MAX_HEADER_SIZE) y el tema con su longitud.
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "python"))
from mqtt import paquetes as pq  # noqa: E402

R = {}


def coma(x, dec=1):
    return f"{x:,.{dec}f}".replace(",", " ").replace(".", ",") \
        .replace(" ", " ") if abs(x) >= 10000 else \
        f"{x:.{dec}f}".replace(".", ",")


def entero(n):
    return f"{n:,}".replace(",", " ")


# --- 1. Longitud restante --------------------------------------------
for v in (127, 128, 321, 16383, 16384):
    b = pq.codificar_longitud(v)
    R[f"lr_{v}"] = " ".join(f"0x{x:02X}" for x in b)
    R[f"lr_{v}_n"] = str(len(b))
R["lr_max"] = entero(268_435_455)
R["lr_max_mib"] = "≈ " + coma(268_435_455 / 2**20, 0) + " MiB"
# 321 = 2·128 + 65 → primer byte 65 + 128 (sigue), segundo byte 2
R["lr_321_resto"] = str(321 % 128)
R["lr_321_cociente"] = str(321 // 128)

# --- 2. Tamaño de un mensaje típico del libro -------------------------
TEMA = "libro/a1b2c3/temperatura"
CARGA = b'{"temp":23.4,"n":125,"rssi":-61,"heap":231456}'
R["tema_len"] = str(len(TEMA))
R["carga_len"] = str(len(CARGA))
p0 = pq.publish(TEMA, CARGA, 0)
p1 = pq.publish(TEMA, CARGA, 1, ident=1)
ack = pq.ack("PUBACK", 1)
R["pub0_bytes"] = str(len(p0))
R["pub1_bytes"] = str(len(p1))
R["puback_bytes"] = str(len(ack))
R["sobre0_pct"] = "≈ " + coma(100 * (len(p0) - len(CARGA)) / len(p0), 0) \
    + " %"
qos_bytes = {0: len(p0), 1: len(p1) + len(ack),
             2: len(p1) + 3 * len(ack)}
qos_paquetes = {0: 1, 1: 2, 2: 4}
for q in (0, 1, 2):
    R[f"q{q}_bytes"] = str(qos_bytes[q])
    R[f"q{q}_paquetes"] = str(qos_paquetes[q])
    con_ip = qos_bytes[q] + 40 * qos_paquetes[q]
    R[f"q{q}_bytes_ip"] = str(con_ip)
R["q2_q0_ratio_ip"] = "≈ " + coma((qos_bytes[2] + 160) / (qos_bytes[0] + 40),
                                  1)
# Con TLS 1.2 (AES-GCM): 29 B más por registro (un registro por paquete)
R["tls_por_registro"] = str(5 + 8 + 16)
R["q0_bytes_tls"] = str(qos_bytes[0] + 40 + 29)

# --- 3. Keep alive ------------------------------------------------------
for ka in (15, 60):
    R[f"ka{ka}_corte"] = coma(1.5 * ka, 1).replace(",0", "") + " s"
s = 65535
R["ka_max"] = f"{s // 3600} h {s % 3600 // 60} min {s % 60} s"
# Tráfico de keep alive sin datos: PINGREQ + PINGRESP (2 + 2 B) + IP
ping = len(pq.pingreq()) * 2
R["ping_bytes"] = str(ping)
for ka in (15, 20, 60):   # 20 s: solución 8
    R[f"ping_parejas_{ka}"] = entero(86400 // ka)
    dia = 86400 / ka * (ping + 80)
    R[f"ping_dia_{ka}"] = "≈ " + coma(dia / 1000, 0) + " kB"

# --- 4. Un sensor que publica cada 10 s --------------------------------
n_dia = 86400 // 10
R["msgs_dia_10s"] = entero(n_dia)
R["mb_dia_q0"] = "≈ " + coma(n_dia * (qos_bytes[0] + 40) / 1e6, 2) + " MB"
R["mb_dia_q2"] = "≈ " + coma(n_dia * (qos_bytes[2] + 160) / 1e6, 2) \
    + " MB"
R["mb_mes_q0"] = "≈ " + coma(30 * n_dia * (qos_bytes[0] + 40) / 1e6, 0) \
    + " MB"

# --- 5. PubSubClient -----------------------------------------------------
BUF, CAB = 256, 5
R["pubsub_buf"] = str(BUF)
R["pubsub_max_carga"] = str(BUF - CAB - 2 - len(TEMA))
R["pubsub_max_carga_512"] = str(512 - CAB - 2 - len(TEMA))

# --- 6. Ejercicios ---------------------------------------------------------
# Ej. 3: longitud restante de 200 y de 20 000
for v in (200, 20000):
    R[f"e_lr_{v}"] = " ".join(f"0x{x:02X}" for x in
                              pq.codificar_longitud(v))
# Ej. 4: CONNECT con id «s1», keep alive 15, sin usuario ni will
c = pq.connect("s1", 15)
R["e_connect_bytes"] = str(len(c))
R["e_connect_hex"] = " ".join(f"{x:02X}" for x in c)
# Ej. 7: 50 sensores cada 5 s con QoS 1 → mensajes/s y kbit/s en el broker
n_s, per = 50, 5
R["e7_msgs_s"] = coma(n_s / per, 0)
R["e7_kbit_s"] = "≈ " + coma(n_s / per * (qos_bytes[1] + 80) * 8 / 1000, 1) \
    + " kbit/s"
# Ej. 8: keep alive para detectar una caída en menos de 30 s
R["e8_ka_max"] = "20 s"     # 1,5 × 20 = 30
# Ej. 10 (diseño): 200 placas, keep alive 30 s, sin datos
R["e10_pings_s"] = "≈ " + coma(200 / 30, 1)
R["e10_kb_dia"] = "≈ " + coma(200 * 86400 / 30 * (ping + 80) / 1e6, 1) \
    + " MB"

print(json.dumps(R, ensure_ascii=False))
