"""Capítulo 63 — Node-RED: cuentas del texto y de las soluciones.

Supuestos (se dicen en el texto):
  - Una sala con una onda diaria de ±2 °C y ruido gaussiano de 0,05 °C,
    redondeada a 0,1 °C como la publica el 59b, cada 10 s
    (nodered.filtros.serie_sintetica, semilla fija). Es una hipótesis
    de trabajo, no una medida.
  - Para la histéresis, la misma serie centrada en 29 °C con ruido de
    0,15 °C: una sala que ronda el umbral de 30 °C.
  - SDM120 a 2400 baudios 8N1 (10 bits por carácter, como lo programa
    el capítulo 54); petición RTU de 8 B; respuesta de 5 + 2·N B para N
    registros; silencio de 3,5 caracteres antes de cada trama (MODBUS
    over Serial Line V1.02). No cuenta lo que tarda el medidor en
    contestar: hay que medirlo.
Lo que no es supuesto se calcula o se mide aquí: el tamaño real de una
base SQLite con la tabla y el índice del flujo.
"""
import json
import sqlite3
import sys
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO / "python"))
from nodered import filtros as Fi  # noqa: E402

R = {}


def coma(x, dec=1):
    t = f"{x:,.{dec}f}".replace(",", " ").replace(".", ",")
    return t if abs(x) >= 10000 else t.replace(" ", "")


DIA = 86400
T = 10                                   # s entre medidas
R["t"] = f"{T} s"
R["msgs_dia"] = coma(DIA / T, 0)

# --- Banda muerta (nodo filter) ----------------------------------------
serie = Fi.serie_sintetica(horas=24, periodo_s=T)
n = len(serie)
for banda in (0.1, 0.2, 0.5):
    k = len(Fi.banda_muerta(serie, banda))
    clave = str(banda).replace(".", "")
    R[f"banda{clave}_pasan"] = coma(k, 0)
    R[f"banda{clave}_pct"] = f"{coma(100 * k / n, 1)} %"
    R[f"banda{clave}_ahorro"] = f"{coma(100 * (1 - k / n), 1)} %"
# Igual con «deadband» (sin el igual) a 0,1 °C: los saltos de 0,1 exactos
k_estricta = len(Fi.banda_muerta(serie, 0.1, igual=False))
R["banda01_estricta_pasan"] = coma(k_estricta, 0)

# Puntos que guarda la gráfica del panel: 6 h, 10 placas
puntos_6h = 6 * 3600 / T * 10
R["grafica_puntos"] = coma(puntos_6h, 0)
k02 = len(Fi.banda_muerta(serie, 0.2))
R["grafica_puntos_banda"] = "≈ " + coma(puntos_6h * k02 / n, 0)

# --- Histéresis ------------------------------------------------------
cerca = Fi.serie_sintetica(horas=24, periodo_s=T, media=29.0,
                           ruido=0.15)
R["hist_cruces"] = coma(Fi.cruces_sin_histeresis(cerca, 30.0), 0)
avisos = Fi.histeresis(cerca, 30.0, 28.0)
R["hist_avisos"] = coma(len(avisos), 0)
R["hist_alertas"] = coma(sum(1 for _, k in avisos if k == "alerta"), 0)
R["hist_maxima"] = f"{coma(max(cerca), 1)} °C"

# --- InfluxDB por lotes ------------------------------------------------
N = 10
R["influx_sin_lote"] = coma(N * DIA / T, 0)
R["influx_lote6"] = coma(N * DIA / T / 6, 0)

# --- SQLite: tamaño medido con la tabla y el índice del flujo -----------
flujo = json.loads((REPO / "node-red" / "63-guardar-avisar.json")
                   .read_text(encoding="utf-8"))
sql = {x["id"]: x["sql"] for x in flujo if x["type"] == "sqlite"}
with tempfile.TemporaryDirectory() as d:
    ruta = Path(d) / "m.sqlite"
    db = sqlite3.connect(ruta)
    db.executescript(sql["sqlite-crear"])
    filas = [{"placa": f"{0xa1b2c0 + p:06x}", "t": 1796256000 + i * T,
              "temp": serie[i], "rssi": -60 - p}
             for p in range(N) for i in range(n)]
    db.executemany(sql["sqlite-insertar"], filas)
    db.commit()
    db.execute("VACUUM")
    db.close()
    tam = ruta.stat().st_size
R["sqlite_filas_dia"] = coma(len(filas), 0)
R["sqlite_mib_dia"] = f"{coma(tam / 2**20, 1)} MiB"
R["sqlite_b_fila"] = f"≈ {coma(tam / len(filas), 0)} B"
R["sqlite_gib_anio"] = f"≈ {coma(tam * 365 / 2**30, 1)} GiB"

# --- 63a: preguntar por HTTP frente a MQTT -----------------------------
T_ORDEN = 5
R["t_orden"] = f"{T_ORDEN} s"
R["get_dia"] = coma(DIA / T_ORDEN, 0)
R["post_dia"] = coma(DIA / T, 0)
R["espera_media"] = f"{coma(T_ORDEN / 2, 1)} s"
R["peticiones_dia_63a"] = coma(DIA / T_ORDEN + DIA / T, 0)


# --- Modbus: ciclo de la pasarela -------------------------------------
def transaccion_ms(registros, baudios, bits=10):
    tc = bits / baudios
    return (8 + 5 + 2 * registros + 2 * 3.5) * tc * 1e3


R["mb_tc_ms"] = f"{coma(10 / 2400 * 1e3, 2)} ms"
R["mb_una_ms"] = f"≈ {coma(transaccion_ms(2, 2400), 0)} ms"
R["mb_cinco_ms"] = f"≈ {coma(5 * transaccion_ms(2, 2400), 0)} ms"
R["mb_bloque_ms"] = f"≈ {coma(transaccion_ms(74, 2400), 0)} ms"
R["mb_ocupacion"] = f"≈ {coma(100 * 5 * transaccion_ms(2, 2400) / 1e4, 0)} %"

# --- Soluciones -------------------------------------------------------
# 9: 40 placas cada 5 s
P, TP = 40, 5
R["e9_msgs_dia"] = coma(P * DIA / TP, 0)
R["e9_lote6"] = coma(P * DIA / TP / 6, 0)
R["e9_lote50"] = coma(P * DIA / TP / 50, 0)
R["e9_espera_lote50_global"] = f"{coma(50 * TP / P, 2)} s"
R["e9_puntos_6h"] = coma(6 * 3600 / TP * P, 0)
k02_5 = len(Fi.banda_muerta(Fi.serie_sintetica(24, TP), 0.2))
R["e9_puntos_6h_banda"] = "≈ " + coma(6 * 3600 / TP * P * k02_5
                                      / (DIA / TP), 0)
# 10: 25 placas preguntando cada 5 s y cada 1 s
R["e10_get_5s"] = coma(25 * DIA / 5, 0)
R["e10_get_1s"] = coma(25 * DIA / 1, 0)
R["e10_rps_5s"] = coma(25 / 5, 0)
R["e10_rps_1s"] = coma(25 / 1, 0)
# 11: Modbus
R["e11_cinco_9600"] = f"≈ {coma(5 * transaccion_ms(2, 9600), 0)} ms"
R["e11_bloque_9600"] = f"≈ {coma(transaccion_ms(74, 9600), 0)} ms"
R["e11_resp_74"] = f"{5 + 2 * 74} B"
R["e11_pzem_ms"] = f"≈ {coma(transaccion_ms(10, 9600), 0)} ms"
# 8: medidas de una hora completa
R["e8_n_hora"] = coma(3600 / T, 0)
# 3: el filtro con la serie del enunciado
s3 = [21.0, 21.1, 21.2, 21.1, 21.4, 21.3, 21.6]
for nom, ent in (("out", False), ("in", True)):
    R[f"e3_pasan_{nom}"] = "; ".join(
        coma(s3[i], 1) for i in Fi.banda_muerta(s3, 0.2, con_entrada=ent))
R["e3_resta_64_62"] = repr(21.4 - 21.2).replace(".", ",")
R["e3_resta_66_64"] = repr(21.6 - 21.4).replace(".", ",")
# 3: banda muerta con números de coma flotante
R["e3_resta"] = repr(21.2 - 21.0).replace(".", ",")

print(json.dumps(R, ensure_ascii=False))
