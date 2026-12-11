"""Capítulo 43 — MQTT en producción: banco por QoS, cola, nube y OTA.

Imprime un único JSON {clave: texto ya formateado} que el capítulo
cita con {=cap43.clave}.

1) Banco: lee python/mqtt/banco-resultados.json (lo escribe
   «python -m mqtt.banco»). Si no existe, ejecuta el banco en modo
   rápido y lo guarda. Es una MEDIDA del lado del PC (bucle local,
   sin radio), no una hipótesis.
2) Cola de 43b: tamaño de registro del formato de cola.h.
3) Planes gratuitos: AWS IoT Core (página de precios, consultada el
   2026-12-03): 2 250 000 minutos de conexión y 500 000 mensajes al
   mes durante 12 meses; mensajes medidos en bloques de 5 KB. EMQX
   Serverless (página de precios, misma fecha): 1 000 000 de minutos
   de sesión al mes (dato de investigacion/bibliotecas.json).
4) HIPÓTESIS marcadas como tales: RTT de la red de casa y caudal de
   la descarga OTA. Las medidas reales están pendientes en placa.
"""
import json
import subprocess
import sys
from pathlib import Path

PY = Path(__file__).resolve().parent.parent / "python"
JSON_BANCO = PY / "mqtt" / "banco-resultados.json"
sys.path.insert(0, str(PY))
from mqtt import ha  # noqa: E402

R = {}


def coma(x, dec=1):
    t = f"{x:,.{dec}f}".replace(",", " ").replace(".", ",")
    return t if abs(x) >= 10000 else t.replace(" ", "")


# --- 1. Banco de MQTT por QoS ---------------------------------------------
if not JSON_BANCO.exists():
    subprocess.run([sys.executable, "-m", "mqtt.banco", "--rapido"],
                   cwd=PY, check=True, capture_output=True)
banco = json.loads(JSON_BANCO.read_text(encoding="utf-8"))
R["banco_fecha"] = banco["fecha"][:10]
R["banco_maquina"] = banco["maquina"]
R["banco_mosquitto"] = banco["mosquitto"].replace("mosquitto version ",
                                                  "")
R["banco_python"] = banco["python"]
R["banco_n"] = coma(banco["n_latencia"], 0)
R["banco_m"] = coma(banco["m_caudal"], 0)
R["banco_carga"] = f"{banco['carga_bytes']} B"
cs = banco.get("carga_sistema")
R["banco_carga_sistema"] = (coma(cs, 1) if cs is not None
                            else "sin dato")
q = banco["qos"]
for k in ("0", "1", "2"):
    d = q[k]
    R[f"lat{k}_med"] = "≈ " + coma(d["lat_mediana_us"], 0) + " µs"
    R[f"lat{k}_p95"] = "≈ " + coma(d["lat_p95_us"], 0) + " µs"
    R[f"lat{k}_p99"] = "≈ " + coma(d["lat_p99_us"], 0) + " µs"
    R[f"lat{k}_min"] = "≈ " + coma(d["lat_min_us"], 0) + " µs"
    R[f"caudal{k}"] = "≈ " + coma(round(d["caudal_msg_s"], -1), 0) \
        + " mensajes/s"
    R[f"perdidos{k}"] = str(d["lat_perdidos"])
R["lat_ratio_2_0"] = "≈ " + coma(q["2"]["lat_mediana_us"]
                                 / q["0"]["lat_mediana_us"], 1)
R["caudal_ratio_0_2"] = "≈ " + coma(q["0"]["caudal_msg_s"]
                                    / q["2"]["caudal_msg_s"], 1)
R["caudal_ratio_0_1"] = "≈ " + coma(q["0"]["caudal_msg_s"]
                                    / q["1"]["caudal_msg_s"], 1)
# Mensajes de 64 B a ese caudal, en kbit/s de carga útil
R["caudal0_kbit"] = "≈ " + coma(q["0"]["caudal_msg_s"] * 64 * 8 / 1000,
                                0) + " kbit/s"

# --- 2. Cola persistente del proyecto 43b ---------------------------------
TEMA = "libro/a1b2c3/temperatura"
CARGA = '{"temp":23.4,"n":12345}'
reg = 1 + 4 + 1 + 2 + len(TEMA) + len(CARGA) + 1
R["cola_registro"] = f"{reg} B"
R["cola_tema"] = str(len(TEMA))
R["cola_carga"] = str(len(CARGA))
LIMITE = 64 * 1024
n_reg = LIMITE // reg
R["cola_limite"] = "64 KiB"
R["cola_n"] = coma(n_reg, 0)
R["cola_horas_2s"] = "≈ " + coma(n_reg * 2 / 3600, 1) + " h"
R["cola_horas_60s"] = "≈ " + coma(n_reg * 60 / 3600, 0) + " h"
# Vaciado con un mensaje en vuelo: un mensaje por RTT (HIPÓTESIS: 20 ms)
RTT = 0.020
R["rtt_hip"] = "20 ms"
R["cola_vaciado_msg_s"] = "≈ " + coma(1 / RTT, 0) + " mensajes/s"
backlog = 2 * 3600 / 2          # 2 h sin red midiendo cada 2 s
R["cola_backlog_2h"] = coma(backlog, 0)
R["cola_vaciado_s"] = "≈ " + coma(backlog * RTT, 0) + " s"
# con 10 en vuelo (cota superior si el broker contesta igual)
R["cola_vaciado_10_s"] = "≈ " + coma(backlog * RTT / 10, 1) + " s"

# --- 3. Descubrimiento de Home Assistant ----------------------------------
c = json.dumps(ha.carga("a1b2c3"), separators=(",", ":"))
R["ha_bytes"] = f"{len(c.encode())} B"
R["ha_componentes"] = str(len(ha.carga("a1b2c3")["components"]))

# --- 4. Planes gratuitos en la nube ---------------------------------------
MIN_MES = 60 * 24 * 31
R["aws_min"] = coma(2_250_000, 0)
R["aws_msgs"] = coma(500_000, 0)
R["aws_disp_247"] = "≈ " + coma(2_250_000 / MIN_MES, 0)
R["aws_msgs_dia"] = "≈ " + coma(500_000 / 31, 0)
R["aws_periodo_1disp"] = "≈ " + coma(31 * 86400 / 500_000, 1) + " s"
# 10 sensores cada 60 s
m10 = 10 * 31 * 86400 / 60
R["aws_10x60_msgs"] = "≈ " + coma(m10, 0)
R["aws_10x60_pct"] = "≈ " + coma(100 * m10 / 500_000, 0) + " %"
R["emqx_min"] = coma(1_000_000, 0)
R["emqx_disp_247"] = "≈ " + coma(1_000_000 / MIN_MES, 0)

# --- 5. OTA (HIPÓTESIS: 1 MB de firmware, 1 Mbit/s útiles por WiFi) --------
R["ota_tam"] = "1 MB"
R["ota_tasa"] = "1 Mbit/s"
R["ota_s"] = "≈ " + coma(1e6 * 8 / 1e6, 0) + " s"
R["ota_s_lento"] = "≈ " + coma(1e6 * 8 / 0.2e6, 0) + " s"

# --- 6. Ejercicios ----------------------------------------------------------
# Ej. 5: cola de 64 KiB con medidas cada 10 s → horas sin red
R["e5_horas"] = "≈ " + coma(n_reg * 10 / 3600, 1) + " h"
# Ej. 6: 30 sensores × 1 msg/5 s; ¿cabe en el caudal QoS 1 del banco?
R["e6_msgs_s"] = coma(30 / 5, 0)
R["e6_margen"] = "≈ " + coma(q["1"]["caudal_msg_s"] / 6, 0)

R["e5_dias_5min"] = "≈ " + coma(n_reg * 300 / 86400, 0) + " días"
# Ej. 7: vaciar la cola llena con un mensaje en vuelo y RTT de 20 ms
R["e7_s"] = "≈ " + coma(n_reg * RTT, 0) + " s"
# Ej. 9: 5 dispositivos con 500 000 mensajes en 31 días
per5 = 31 * 86400 * 5 / 500_000
R["e9_periodo"] = "≈ " + coma(per5, 1) + " s"
R["e9_periodo_medida_agrupado"] = "≈ " + coma(per5 / 6, 1) + " s"
# Ej. 10: 8 h sin red midiendo cada 30 s
n8 = 8 * 3600 // 30
R["e10_registros"] = coma(n8, 0)
R["e10_bytes"] = "≈ " + coma(n8 * reg / 1024, 1) + " KiB"
# Ej. 14: línea de InfluxDB
from mqtt.a_influx import linea  # noqa: E402
R["e14_linea"] = linea("libro/a1b2c3/temperatura",
                       b'{"temp":21.5,"n":12,"rssi":-60}', 1_000_000_000)

print(json.dumps(R, ensure_ascii=False))
