"""Capítulo 62 — Home Assistant y ESPHome: cuentas del texto.

Supuestos (se dicen en el texto):
  - sondeo REST cada 30 s (scan_interval del paquete placa_rest) y
    cambios que ocurren en un instante cualquiera del intervalo;
  - 200 B de cabeceras HTTP por petición y respuesta (HIPÓTESIS);
  - persiana de 18 s de subida medida con ±0,5 s (HIPÓTESIS);
  - SDM120 a 2400 baudios 8N1: 10 bits por byte.
Lo que no es supuesto sale del repositorio: las claves de
secrets.ejemplo.yaml, el JSON de la placa simulada, los tiempos de
proxy-ble.yaml y los tamaños de esphome/compilacion.json.
"""
import base64
import json
import re
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO / "python"))
from ha import psicrometria as P  # noqa: E402
from ha.placa_simulada import PlacaSimulada  # noqa: E402

R = {}


def c(x, d=1):
    """Número con coma decimal y separador de miles fino."""
    s = f"{x:,.{d}f}".replace(",", " ").replace(".", ",")
    return s.replace(" ", " ")


# --- Física: presión de vapor, DPV y punto de rocío ---
R["es25"] = f"≈ {c(P.presion_saturacion_kpa(25), 2)} kPa"
R["es15"] = f"≈ {c(P.presion_saturacion_kpa(15), 2)} kPa"
R["dpv25_50"] = f"≈ {c(P.deficit_kpa(25, 50), 2)} kPa"
R["dpv25_80"] = f"≈ {c(P.deficit_kpa(25, 80), 2)} kPa"
R["dpv15_50"] = f"≈ {c(P.deficit_kpa(15, 50), 2)} kPa"
R["dpv30_40"] = f"≈ {c(P.deficit_kpa(30, 40), 2)} kPa"
R["rocio25_50"] = f"≈ {c(P.punto_rocio(25, 50), 1)} °C"
R["rocio20_70"] = f"≈ {c(P.punto_rocio(20, 70), 1)} °C"
# sensibilidad: un error de ±2 % en la HR a 25 °C
R["dpv_err_hr2"] = f"≈ {c(P.presion_saturacion_kpa(25) * 0.02, 2)} kPa"
# un error de ±0,5 °C a 25 °C y 50 %
d = (P.deficit_kpa(25.5, 50) - P.deficit_kpa(24.5, 50)) / 2
R["dpv_err_t05"] = f"≈ {c(d, 3)} kPa"
# subida de es por grado a 25 °C, en %
R["es_pct_grado"] = f"≈ {c(100 * (P.presion_saturacion_kpa(26) / P.presion_saturacion_kpa(25) - 1), 1)} %"

# --- Claves de la API nativa ---
txt = (REPO / "esphome" / "secrets.ejemplo.yaml").read_text(encoding="utf-8")
claves = re.findall(r'api_\w+: "([^"]+)"', txt)
R["clave_bytes"] = f"{len(base64.b64decode(claves[0]))} bytes"
R["clave_caracteres"] = f"{len(claves[0])} caracteres"
R["clave_bits"] = f"{len(base64.b64decode(claves[0])) * 8} bits"

# --- Sondeo REST frente a aviso por WebSocket ---
T = 30
R["sondeo_t"] = f"{T} s"
R["sondeo_media"] = f"{c(T / 2, 0)} s"
R["sondeo_peticiones_dia"] = c(86400 / T, 0)
estado = PlacaSimulada.__new__(PlacaSimulada)
estado.temp, estado.rele, estado.rssi, estado.cambios = 41.5, False, -58, 0
json_b = len(PlacaSimulada.estado(estado).encode())
R["json_b"] = f"{json_b} B"
dia_sondeo = 86400 / T * (json_b + 200)
R["sondeo_kb_dia"] = f"≈ {c(dia_sondeo / 1000, 0)} kB"
# aviso: una trama WS por cambio + el estado cada 30 s del 62a
ws_b = json_b + 2                       # cabecera de trama < 126 B
R["ws_b"] = f"{ws_b} B"
R["ws_kb_dia"] = f"≈ {c(86400 / 30 * ws_b / 1000, 0)} kB"

# --- Persiana por tiempo ---
R["persiana_err"] = f"≈ {c(100 * 0.5 / 18, 1)} %"
R["persiana_err_10"] = f"≈ {c(100 * 10 * 0.5 / 18, 0)} %"

# --- Proxy Bluetooth: fracción del tiempo escuchando ---
px = (REPO / "esphome" / "proxy-ble.yaml").read_text(encoding="utf-8")
iv = int(re.search(r"interval: (\d+)ms", px).group(1))
wn = int(re.search(r"window: (\d+)ms", px).group(1))
R["ble_intervalo"] = f"{iv} ms"
R["ble_ventana"] = f"{wn} ms"
R["ble_ciclo"] = f"≈ {c(100 * wn / iv, 1)} %"
R["ble_wifi"] = f"{iv - wn} ms"

# --- Modbus del SDM120: una lectura de un FP32 ---
bits = 10
peticion, respuesta = 8, 5 + 4          # dir, func, n, 4 datos, CRC
t_tramas = (peticion + respuesta) * bits / 2400
t_silencios = 2 * 3.5 * bits / 2400
R["mb_bytes"] = f"{peticion + respuesta} B"
R["mb_ms"] = f"≈ {c(1000 * (t_tramas + t_silencios), 0)} ms"
R["mb_5_ms"] = f"≈ {c(5000 * (t_tramas + t_silencios), 0)} ms"
R["pot_max"] = f"{c(25 * 230, 0)} W"

# --- Lo que ocupa cada placa ESPHome (compilado el 2026-12-03) ---
comp = json.loads((REPO / "esphome" / "compilacion.json").read_text())
res = comp["resultados"]
for nombre, clave in (("estacion-salon", "estacion"),
                      ("proxy-ble", "proxy"), ("medidor-casa", "medidor"),
                      ("pantalla-entrada", "pantalla")):
    f, ftot = res[nombre]["flash"]
    r, rtot = res[nombre]["ram"]
    R[f"{clave}_flash_kib"] = f"≈ {c(f / 1024, 0)} KiB"
    R[f"{clave}_flash_pct"] = f"≈ {c(100 * f / ftot, 0)} %"
    R[f"{clave}_ram_kib"] = f"≈ {c(r / 1024, 0)} KiB"
R["proxy_mas_flash"] = (f"≈ {c((res['proxy-ble']['flash'][0] - res['estacion-salon']['flash'][0]) / 1024, 0)} KiB")
R["particion_kib"] = f"{c(res['estacion-salon']['flash'][1] / 1024, 0)} KiB"

# --- Soluciones de los ejercicios ---
es20 = P.presion_saturacion_kpa(20)
R["e2_es"] = f"≈ {c(es20, 3)} kPa"
R["e2_e"] = f"≈ {c(0.7 * es20, 3)} kPa"
R["e2_dpv"] = f"≈ {c(P.deficit_kpa(20, 70), 3)} kPa"
R["e2_exp"] = f"≈ {c(17.625 * 20 / (20 + 243.04), 4)}"
R["e3_16"] = f"{4 * -(-16 // 3)} caracteres"
R["e3_dec"] = f"≈ 1,16 · 10⁷⁷" if abs(2**256 / 1.157920892e77 - 1) < 1e-3 else "revisar"
for t in (10, 60):
    R[f"e4_media_{t}"] = f"{c(t / 2, 0)} s"
    R[f"e4_pet_{t}"] = c(86400 / t, 0)
    R[f"e4_kb_{t}"] = f"≈ {c(86400 / t * (json_b + 200) / 1000, 0)} kB"
e_aire = 0.5 * P.presion_saturacion_kpa(25)
R["e7_e_aire"] = f"≈ {c(e_aire, 2)} kPa"
R["e7_es_hoja"] = f"≈ {c(P.presion_saturacion_kpa(23), 2)} kPa"
R["e7_dpv_hoja"] = f"≈ {c(P.presion_saturacion_kpa(23) - e_aire, 2)} kPa"
R["e13_1100"] = f"{c(100 * 1100 / 1100, 0)} %"
R["e13_640"] = f"≈ {c(100 * 30 / 640, 1)} %"

print(json.dumps(R, ensure_ascii=False))
