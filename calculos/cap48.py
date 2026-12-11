"""Capítulo 48 — Redes Zigbee: enlace con el RCP, saltos, OTA y escaneo.

Imprime un único JSON {clave: texto ya formateado} que el capítulo cita
con {=cap48.clave}.

Fuentes:
- UART del RCP a 460 800 baudios, 8N1: ZIGBEE_DEFAULT_UART_RCP_RADIO_CONFIG
  (ZigbeeCore.h del núcleo 3.3.13) y esp_ot_config.h del ejemplo ot_rcp de
  ESP-IDF v5.5.
- Capa física y trama: python/zigbee/radio.py y trama.py (IEEE 802.15.4-2006
  y Zigbee Specification 05-3474-21).
- OTA: bloques de 223 B por defecto (addOTAClient en ZigbeeEP.h); cabecera
  del Image Block Response de la ZCL: control, secuencia y comando (3 B),
  estado 1, fabricante 2, tipo 2, versión 4, desplazamiento 4 y tamaño 1.
  Compruébalo en el capítulo OTA Upgrade de la ZCL.
- Tamaño del firmware del 48e: evidencia-compilacion.json (compilación del
  libro); si no está, se usa la HIPÓTESIS de 900 kB.
- Duración del escaneo: [aBaseSuperframeDuration·(2^n + 1)] símbolos por canal
  (IEEE 802.15.4-2006, §7.1.11.1 y §7.5.2.1.3), con aBaseSuperframeDuration =
  aBaseSlotDuration·aNumSuperframeSlots = 60·16 = 960 símbolos (tabla 85). En
  esp-zigbee-lib, scan_duration es esa n: «((1 << scan_duration) + 1) * a
  beacon time» (esp_zigbee_zdo_command.h).

HIPÓTESIS: canal libre, sin reintentos ni esperas del software; son cotas
inferiores de tiempo. Lo real está pendiente de medir en placa.
"""
import json
import math
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "python"))
from zigbee import radio, trama  # noqa: E402

EVID = RAIZ.parent / "evidencia-compilacion.json"
R = {}


def coma(x, dec=1):
    t = f"{x:,.{dec}f}".replace(",", " ").replace(".", ",")
    return t if abs(x) >= 10000 else t.replace(" ", "")


# --- 1. UART entre la pila (S3) y la radio (H2) ------------------------------
BAUD = 460_800
t_byte = 10 / BAUD                                   # inicio + 8 datos + parada
R["baud"] = "460 800 baudios"
R["t_byte_uart"] = "≈ " + coma(t_byte * 1e6, 1) + " µs"
R["t_uart_127"] = "≈ " + coma(127 * t_byte * 1000, 2) + " ms"
R["t_aire_127"] = coma(radio.tiempo_en_aire_us(127) / 1000, 3) + " ms"
R["ratio_uart_aire"] = "≈ " + coma(radio.tiempo_en_aire_us(127) / 1e6 / (127 * t_byte), 1)
R["caudal_uart"] = "≈ " + coma(BAUD / 10 / 1000, 1) + " kB/s"
R["caudal_aire"] = coma(250 / 8, 2) + " kB/s"

# --- 2. Saltos en la malla ---------------------------------------------------
zcl = trama.informe_zcl(1, 0, trama.TIPO_S16, 2345)
psdu = trama.desglose(zcl).psdu
ciclo = radio.ciclo_unicast_us(psdu) / 1000
R["ciclo_salto"] = "≈ " + coma(ciclo, 2) + " ms"
for n in (1, 3, 5):
    R[f"lat_{n}_saltos"] = "≈ " + coma(n * ciclo, 1) + " ms"
R["hijos_def"] = "10"
R["hijos_48d"] = "20"

# --- 3. OTA por Zigbee -------------------------------------------------------
BLOQUE = 223
CAB_RESP = 3 + 1 + 2 + 2 + 4 + 4 + 1                 # 17 B
CAB_REQ = 3 + 1 + 2 + 2 + 4 + 4 + 1                  # control, versión, desplazamiento y máximo: 17 B
tam = None
if EVID.exists():
    for r in json.loads(EVID.read_text(encoding="utf-8")).get("resultados", []):
        if r.get("proyecto") == "48e-ota-zigbee" and r.get("entorno") == "esp32h2" and r.get("flash"):
            tam = r["flash"][0]
origen = "compilación del 48e para el H2"
if tam is None:
    tam, origen = 900_000, "hipótesis"
R["ota_tam"] = "≈ " + coma(tam / 1024, 0) + " KiB"
R["ota_origen"] = origen
bloques = math.ceil(tam / BLOQUE)
frag = math.ceil((BLOQUE + CAB_RESP) / trama.max_carga_aps())
psdu_req = sum(trama.CAPAS.values()) + CAB_REQ
t_bloque = (radio.ciclo_unicast_us(psdu_req) + frag * radio.ciclo_unicast_us(127)) / 1000   # ms
R["ota_bloques"] = coma(bloques, 0)
R["ota_cab_resp"] = f"{CAB_RESP} B"
R["ota_fragmentos"] = str(frag)
R["ota_t_bloque"] = "≈ " + coma(t_bloque, 1) + " ms"
t_total = bloques * t_bloque / 1000
R["ota_t_min"] = "≈ " + coma(t_total / 60, 1) + " min"
R["ota_caudal_max"] = "≈ " + coma(BLOQUE * 8 / t_bloque, 0) + " kbit/s"
# Con una pausa de 50 ms entre bloques (HIPÓTESIS de un servidor prudente):
R["ota_t_50ms"] = "≈ " + coma(bloques * (t_bloque + 50) / 1000 / 60, 0) + " min"

# --- 4. Escaneo de canales ----------------------------------------------------
BASE = 960                                            # símbolos
for n in (3, 5):
    t_canal = (2 ** n + 1) * BASE * radio.SIMBOLO_US / 1e6
    R[f"scan_{n}_canal"] = "≈ " + coma(t_canal * 1000, 0) + " ms"
    R[f"scan_{n}_total"] = "≈ " + coma(16 * t_canal, 1) + " s"

# --- 5. Ejercicios -----------------------------------------------------------
R["e5_bloques_64"] = coma(math.ceil(tam / 64), 0)
# 59 = 53 octetos de MAC + unos 6 de entramado Spinel: HIPÓTESIS (sol. 7)
R["e7_t_uart_59"] = "≈ " + coma(59 * t_byte * 1000, 2) + " ms"
R["e7_t_uart_59_115"] = "≈ " + coma(59 * 10 / 115_200 * 1000, 2) + " ms"
R["e7_t_aire_59"] = coma(radio.tiempo_en_aire_us(53) / 1000, 3) + " ms"
R["e9_lat_4"] = "≈ " + coma(4 * ciclo, 1) + " ms"

print(json.dumps(R, ensure_ascii=False, indent=1))
