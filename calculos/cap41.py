"""Capítulo 41 — HTTP y la web en el ESP32.

Imprime un único JSON {clave: texto ya formateado} que el capítulo
cita con {=cap41.clave}.

Fuentes de los datos de entrada:
- Tabla de particiones default.csv del núcleo 3.3.13 (dos ranuras OTA
  de 0x140000 bytes) y min_spiffs.csv (0x1E0000).
- Tamaño de las páginas de proyectos/41b-servidor-web-asincrono/data
  (se miden los archivos del repositorio).
- Tamaño del firmware de 41c: evidencia-compilacion.json (si existe).
- RFC 6455 (WebSocket): cabecera de 2 bytes para cargas de hasta 125
  bytes, más 4 bytes de máscara en las tramas del navegador.
- Fecha de caducidad de ISRG Root X1: 4 de junio de 2035 (openssl x509
  -enddate sobre /etc/ssl/certs/ISRG_Root_X1.pem).
Hipótesis de cada cálculo: en los comentarios.
"""
import datetime
import json
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
LIBRO = REPO.parent
out = {}


def coma(x, dec=1):
    return f"{x:.{dec}f}".replace(".", ",")


# --- Particiones y OTA --------------------------------------------
RANURA = 0x140000
out["ranura_default"] = f"{RANURA} B ({coma(RANURA / 2**20, 2)} MiB)"
out["ranura_min_spiffs"] = f"{0x1E0000} B ({coma(0x1E0000 / 2**20, 3)} MiB)"
fw = None
evid = LIBRO / "evidencia-compilacion.json"
if evid.exists():
    for r in json.loads(evid.read_text(encoding="utf-8"))["resultados"]:
        if r["proyecto"] == "41c-ota-y-rollback" and \
                r["entorno"] == "esp32" and r.get("flash"):
            fw = r["flash"][0]
if fw:
    out["fw_41c"] = f"{fw} B"
    out["fw_41c_pct"] = f"≈ {fw / RANURA * 100:.0f} %"
else:
    out["fw_41c"] = "(compila 41c para verlo)"
    out["fw_41c_pct"] = "(compila 41c para verlo)"
# Descarga de 1 MiB a 2 y a 10 Mbit/s útiles (hipótesis)
for mbit in (2, 10):
    out[f"descarga_1mib_{mbit}"] = f"≈ {coma(2**20 * 8 / (mbit * 1e6), 1)} s"

# --- Páginas en LittleFS ---------------------------------------------
data = REPO / "proyectos" / "41b-servidor-web-asincrono" / "data"
tam = {p.name: p.stat().st_size for p in sorted(data.iterdir())}
out["data_total"] = f"{sum(tam.values())} B"
for nombre, t in tam.items():
    out["data_" + nombre.replace(".", "_")] = f"{t} B"

# --- WebSocket frente a consultas periódicas -------------------------
# JSON de estado de ejemplo (como el de 41b)
estado = json.dumps({"placa": "placa", "uptime_s": 12345, "rssi": -61,
                     "led": False, "temperatura": 41.5,
                     "clientes_ws": 1}, separators=(",", ":"))
n = len(estado)
out["json_estado"] = f"{n} B"
HZ = 2                                   # 2 actualizaciones por segundo
ws = (n + 2) * HZ                        # cabecera de 2 B
# Hipótesis: petición del navegador ≈ 350 B de cabeceras y respuesta
# ≈ 150 B de cabeceras (cambian con el navegador; míralas en F12).
http = (350 + 150 + n) * HZ
out["ws_bps"] = f"≈ {ws} B/s"
out["poll_bps"] = f"≈ {http} B/s"
out["ws_ahorro"] = f"≈ {http / ws:.0f} veces"

# --- Latencia de una petición HTTPS ------------------------------------
# Viajes de ida y vuelta (RTT): DNS 1, TCP 1, TLS 1.2 2 (TLS 1.3: 1),
# petición 1. RTT de 30 ms hasta el servidor (hipótesis).
RTT = 30
out["rtt"] = f"{RTT} ms"
out["https12"] = f"{(1 + 1 + 2 + 1) * RTT} ms"
out["https13"] = f"{(1 + 1 + 1 + 1) * RTT} ms"
out["http_simple"] = f"{(1 + 1 + 1) * RTT} ms"

# --- Caducidad del certificado raíz ----------------------------------
hoy = datetime.date(2026, 12, 3)
cad = datetime.date(2035, 6, 4)
out["dias_x1"] = f"{(cad - hoy).days} días"
out["anios_x1"] = f"≈ {coma((cad - hoy).days / 365.25, 1)} años"

# --- Consultas REST ------------------------------------------------------
# Reintentos de requests con backoff_factor 0,3: esperas 0, 0,6, 1,2 s
# (urllib3 2.x: factor·2^(n−1), sin espera antes del 1.º reintento).
esperas = [0.0] + [0.3 * 2 ** (k - 1) for k in (2, 3)]
out["esperas_retry"] = (f"{coma(esperas[0], 0)}; {coma(esperas[1], 1)} y "
                        f"{coma(esperas[2], 1)} s")

# --- Soluciones de los ejercicios -------------------------------------
out["e1_12"] = f"{5 * 50} ms"
out["e1_13"] = f"{4 * 50} ms"
out["e1_seg"] = f"{1 * 50} ms"
ws5 = (150 + 2) * 5
http5 = (350 + 150 + 150) * 5
out["e2_ws"] = f"{ws5} B/s"
out["e2_http"] = f"{http5} B/s"
out["e2_veces"] = f"≈ {coma(http5 / ws5, 1)}"
FW = 1_150_000
out["e3_default"] = f"≈ {coma(FW / RANURA * 100, 1)} %"
out["e3_min"] = f"≈ {coma(FW / 0x1E0000 * 100, 1)} %"
out["e4_3"] = f"≈ {coma(FW * 8 / 3e6, 1)} s"
out["e4_05"] = f"≈ {coma(FW * 8 / 0.5e6, 1)} s"
total_bits = 50 * 1.2e6 * 8
out["e12_total"] = f"{total_bits / 20e6:.0f} s"
out["e12_una"] = f"≈ {coma(1.2e6 * 8 / 20e6, 2)} s"
out["e12_mbit"] = f"{total_bits / 1e6:.0f} Mbit"
print(json.dumps(out, ensure_ascii=False))
