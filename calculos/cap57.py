"""Capítulo 57 (Python y el ESP32): tamaños de trama, ocupación de la
línea, plazos y bytes por medida en cada transporte.

Imprime un único JSON {clave: texto ya formateado} para el maquetador.
Datos y fuentes:
  - trama de 57a: 0x7E, largo, secuencia, datos, CRC de 2 B (cap. 10);
    MEDIDA de 8 B, ORDEN de 6 B, RESPUESTA de 7 B (main.cpp de 57a y
    esp32pc/tramas.py, que se importa);
  - UART 8N1: 10 bits por byte;
  - MQTT 3.1.1 (OASIS), 3.1.2.10: el servidor corta la conexión tras
    1,5 veces el keepalive sin paquetes; 57b usa keepalive 15 s;
    PUBLISH QoS 0: cabecera fija de 2 B (largo < 128), 2 B de largo
    del tema y el tema;
  - cabeceras IPv4 (20 B, RFC 791), UDP (8 B, RFC 768) y TCP sin
    opciones (20 B, RFC 793);
  - esp32pc/serie.py: plazo de respuesta 0,5 s y 3 intentos.
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "python"))
from esp32pc import Medida, Orden, tramas  # noqa: E402
from esp32pc.simulado import _json_57b  # noqa: E402


def num(x, dec=1):
    s = f"{x:,.{dec}f}"
    return s.replace(",", " ").replace(".", ",").replace(" ", ".")


r = {}
m = Medida(123456, 45.67, False, "a1b2c3")
t_med = tramas.trama(1, tramas.datos_medida(m))
t_ord = tramas.trama(2, tramas.datos_orden(Orden("led", 1)))
r["trama_medida"] = f"{len(t_med)} B"
r["trama_orden"] = f"{len(t_ord)} B"
r["trama_medida_hex"] = " ".join(f"{b:02X}" for b in t_med)
r["trama_orden_hex"] = " ".join(f"{b:02X}" for b in t_ord)
t_ms = len(t_med) * 10 / 115200 * 1e3
r["trama_medida_ms"] = f"≈ {num(t_ms, 2)} ms"
r["tramas_max_s"] = f"≈ {num(115200 / 10 / len(t_med), 0)}"
r["uso_50ms"] = f"≈ {num(len(t_med) * 20 * 10 / 115200 * 100, 1)} %"
r["uso_1s"] = f"≈ {num(len(t_med) * 10 / 115200 * 100, 2)} %"
r["crc_no_detecta"] = f"≈ {num(2**-16 * 1e5, 1)} · 10⁻⁵"
r["espera_max_s"] = f"{num(0.5 * 3, 1)} s"
r["will_s"] = f"{num(1.5 * 15, 1)} s"
j = _json_57b(m)
r["json_ejemplo"] = j
r["json_b"] = f"{len(j.encode())} B"
r["json_vs_bin"] = f"≈ {num(len(j.encode()) / 8, 1)}"
tema = "esp32pc/a1b2c3/medida"
pub = 2 + 2 + len(tema) + len(j.encode())
r["mqtt_pub_b"] = f"{pub} B"
r["mqtt_ip_b"] = f"{pub + 20 + 20} B"
r["udp_ip_b"] = f"{len(j.encode()) + 28} B"
r["serie_bits"] = f"{len(t_med) * 10}"
# CSV: una fila de ejemplo y un día a 1 Hz
fila = "2026-12-03T10:15:42.123+00:00,serie,a1b2c3,123456,45.67,0\r\n"
r["csv_fila_b"] = f"{len(fila)} B"
r["csv_dia_mb"] = f"≈ {num(len(fila) * 86400 / 1e6, 1)} MB"
r["serie_maximo_s"] = f"{num(10000 / 20, 0)} s"
# ---- ejercicios
e1 = tramas.trama(5, tramas.datos_orden(Orden("periodo", 500)))
r["e1_hex"] = " ".join(f"{b:02X}" for b in e1)
r["e1_sin_crc"] = " ".join(f"{b:02X}" for b in e1[:-2])
r["e1_crc"] = f"0x{int.from_bytes(e1[-2:], 'big'):04X}"
r["e1_b"] = f"{len(e1)} B"
e3 = tramas.trama(9, tramas.datos_respuesta(2, 1, 10))
r["e3_hex"] = " ".join(f"{b:02X}" for b in e3)
r["e5_min_ms"] = f"≈ {num(t_ms, 2)} ms"
filas = 20 * 7 * 86400
r["e11_filas"] = num(filas, 0)
r["e11_mb"] = f"≈ {num(filas * len(fila) / 1e6, 0)} MB"
r["e11_ram_gb"] = f"≈ {num(filas * 200 / 1e9, 1)} GB"
print(json.dumps(r, ensure_ascii=False))
