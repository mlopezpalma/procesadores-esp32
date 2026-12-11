"""Capítulo 59 — Páginas web: cuentas del texto.

Imprime un único JSON {clave: texto ya formateado} que el capítulo
cita con {=cap59.clave}.

1) Tamaños de la página del 59c, sin comprimir y con gzip: los da
   python/web/empaquetar.py sobre los archivos reales.
2) Bytes de un mensaje de temperatura del 59b, por MQTT y por
   WebSocket (MQTT 3.1.1, sección 3.3; RFC 6455, sección 5.2).
3) Web Serial: capacidad de una UART a 115 200 baudios en 8N1 y la
   ocupación con las líneas del 59a.
4) MQTT.js: tamaño de dist/mqtt.min.js 5.17.0 (archivo descargado
   y comprobado con su hash SRI).
"""
import json
import sys
from pathlib import Path

PY = Path(__file__).resolve().parent.parent / "python"
sys.path.insert(0, str(PY))
from web import empaquetar  # noqa: E402

R = {}


def coma(x, dec=1):
    t = f"{x:,.{dec}f}".replace(",", " ").replace(".", ",")
    return t if abs(x) >= 10000 else t.replace(" ", "")


# --- 1. La página del 59c, comprimida ----------------------------------
crudo = gz = 0
n = 0
for f in empaquetar.necesarios():
    datos = f.read_bytes()
    crudo += len(datos)
    gz += len(empaquetar.comprimir(datos))
    n += 1
R["placa_archivos"] = str(n)
R["placa_crudo"] = coma(crudo, 0) + " B"
R["placa_gz"] = coma(gz, 0) + " B"
R["placa_ahorro"] = coma(100 * (1 - gz / crudo), 0) + " %"
# Hipótesis: WiFi útil de 1 Mbit/s con señal débil.
R["placa_ms_1mbit"] = "≈ " + coma(gz * 8 / 1e6 * 1000, 0) + " ms"
R["placa_ms_1mbit_crudo"] = "≈ " + coma(crudo * 8 / 1e6 * 1000, 0) + \
    " ms"

# --- 2. Un mensaje de temperatura por MQTT y por WebSocket -------------
tema = "libro/a1b2c3/temperatura"
carga = '{"temp":23.4,"n":1234,"rssi":-61}'
resto = 2 + len(tema) + len(carga)             # QoS 0: sin identificador
cab_fija = 1 + (1 if resto < 128 else 2)       # byte 1 + longitud
mqtt = cab_fija + resto
ws_srv = mqtt + (2 if mqtt <= 125 else 4)       # broker → navegador
R["msg_tema"] = str(len(tema))
R["msg_carga"] = str(len(carga))
R["msg_mqtt"] = f"{mqtt} B"
R["msg_ws"] = f"{ws_srv} B"
R["ws_extra_pct"] = coma(100 * (ws_srv - mqtt) / mqtt, 1) + " %"
# Una placa cada 10 s; un panel con 20 placas.
R["panel_20_bps"] = "≈ " + coma(20 * ws_srv / 10, 0) + " B/s"

# --- 3. Web Serial: UART a 115 200 baudios ----------------------------
baudios = 115200
bytes_s = baudios / 10                         # 8N1: 10 bits por byte
linea = '{"t":123456,"adc":2048,"mv":1650,"led":0}\n'
R["uart_bytes_s"] = coma(bytes_s, 0) + " B/s"
R["linea_59a"] = f"{len(linea)} B"
R["ocupa_100ms"] = coma(100 * len(linea) * 10 / bytes_s, 1) + " %"
R["periodo_min_ms"] = "≈ " + coma(1000 * len(linea) / bytes_s, 1) + \
    " ms"

# --- 4. MQTT.js ----------------------------------------------------------
cache = Path.home() / ".cache" / "libro-esp32" / "mqtt-5.17.0.min.js"
tam = cache.stat().st_size if cache.is_file() else 345433
R["mqttjs_kb"] = coma(tam / 1024, 0) + " KiB"
R["mqttjs_veces_placa"] = coma(tam / gz, 0)

# --- 5. Soluciones de los ejercicios ------------------------------------
R["e4_periodo"] = "≈ " + coma(1000 * 120 / bytes_s, 1) + " ms"
tema6 = "casa/planta-baja/salon/a1b2c3/temperatura"
resto6 = 2 + len(tema6) + len(carga)
mqtt6 = 1 + (1 if resto6 < 128 else 2) + resto6
R["e6_tema"] = str(len(tema6))
R["e6_resto"] = str(resto6)
R["e6_mqtt"] = f"{mqtt6} B"
R["e6_ws"] = f"{mqtt6 + (2 if mqtt6 <= 125 else 4)} B"
muestra = "[1764766800000,21.5]"
R["e9_muestra"] = f"{len(muestra)} B"
R["e9_total"] = "≈ " + coma(120 * (len(muestra) + 1) + 1, 0) + " B"
css_gz = len(empaquetar.comprimir(
    (empaquetar.WEB / "comun" / "estilo.css").read_bytes()))
nuevo = gz - css_gz + 40 * 1024 // 4
R["e10_css_gz_antes"] = f"{css_gz} B"
R["e10_total"] = coma(nuevo, 0) + " B"
R["e10_ms"] = "≈ " + coma(nuevo * 8 / 1e6 * 1000, 0) + " ms"
R["e10_304_b"] = coma(n * 150, 0) + " B"
R["e10_304_ms"] = "≈ " + coma(n * 150 * 8 / 1e6 * 1000, 1) + " ms"
placas, periodo, pantallas = 40, 2, 6
msg_s = placas / periodo
R["e11_msg_s"] = coma(msg_s, 0)
R["e11_entrada"] = "≈ " + coma(msg_s * mqtt, 0) + " B/s"
R["e11_salida"] = "≈ " + coma(msg_s * pantallas * ws_srv, 0) + " B/s"
R["e11_reparto"] = coma(msg_s * pantallas, 0)
R["e11_conex_placa"] = str(pantallas)
R["e11_conex_pantalla"] = str(placas)

print(json.dumps(R, ensure_ascii=False))
