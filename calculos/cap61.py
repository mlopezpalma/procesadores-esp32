"""Capítulo 61 — Series temporales: cuentas del texto.

Supuestos (se dicen en el texto):
  - N = 10 sensores, una lectura cada 10 s, 4 campos (temp, hum,
    pres, rssi), como el 61a; lotes de 6 líneas (1 por minuto);
  - 350 B de cabeceras HTTP por petición (hipótesis, sin TLS);
  - entre 1 y 3 B por valor ya comprimido en disco (HIPÓTESIS: el
    motor comprime según cuánto cambian los datos; hay que medirlo).
Lo que no es supuesto sale del código: la línea real del codificador,
el gzip real de un lote y el tamaño de pendientes.h.
"""
import gzip
import json
import re
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO / "python"))
from series import dimensionado as D  # noqa: E402
from series.protocolo_lineas import linea  # noqa: E402

R = {}


def coma(x, dec=1):
    t = f"{x:,.{dec}f}".replace(",", " ").replace(".", ",")
    return t if abs(x) >= 10000 else t.replace(" ", "")


N, T, CAMPOS, LOTE = 10, 10, 4, 6
R["n"], R["t"] = str(N), f"{T} s"

# --- Puntos y líneas ------------------------------------------------------
ej = D.ejemplo_61a()
bl = D.bytes_linea(ej)
R["linea_ej"] = ej
R["linea_b"] = f"{bl} B"
R["lineas_dia_1"] = coma(86400 / T, 0)
R["valores_dia"] = coma(D.puntos_dia(N, T, CAMPOS), 0)
R["valores_anio"] = "≈ " + coma(D.puntos_dia(N, T, CAMPOS) * 365 / 1e6,
                                0) + " millones"

# --- Reducción de resolución ---------------------------------------------
R["puntos_anio_1"] = coma(86400 * 365 / T, 0)
R["medias_anio_1"] = coma(24 * 365, 0)
R["reduccion_veces"] = coma(3600 / T, 0)

# --- Tráfico ----------------------------------------------------------------
t1 = D.trafico_dia(N, T, bl, lote=1)
t6 = D.trafico_dia(N, T, bl, lote=LOTE)
R["trafico_lote1_mb"] = "≈ " + coma(t1 / 1e6, 1) + " MB"
R["trafico_lote6_mb"] = "≈ " + coma(t6 / 1e6, 1) + " MB"
R["trafico_ahorro"] = coma(100 * (1 - t6 / t1), 0) + " %"
R["peticiones_dia_lote6"] = coma(N * 86400 / T / LOTE, 0)
R["trafico_bps"] = "≈ " + coma(t6 / 86400, 0) + " B/s"
# gzip de un lote real de 6 líneas y de uno de 5000
lineas = [linea("ambiente", {"placa": "a1b2c3", "sala": "salon"},
                {"temp": 21.5 + i % 7 / 100, "hum": 48.2 - i % 3 / 10,
                 "pres": 1013.2, "rssi": -61 - i % 4},
                1764766800 + 10 * i) for i in range(5000)]
for n in (6, 5000):
    crudo = ("\n".join(lineas[:n]) + "\n").encode()
    R[f"gzip_{n}"] = coma(100 * len(gzip.compress(crudo)) / len(crudo),
                          0) + " %"

# --- Disco ----------------------------------------------------------------
for b in (1, 3):
    R[f"disco_{b}b_anio"] = "≈ " + coma(
        D.disco(N, T, CAMPOS, b, 365) / 1e6, 0) + " MB"
R["disco_csv_anio"] = "≈ " + coma(N * 86400 / T * bl * 365 / 1e9, 1) + \
    " GB"

# --- Cardinalidad ----------------------------------------------------------
R["series_bien"] = str(N * 1 * CAMPOS)          # placa+sala fija
R["series_rssi_etiqueta"] = coma(N * 61 * (CAMPOS - 1), 0)  # -30…-90

# --- Búfer de pendientes del 61a --------------------------------------------
h = (REPO / "proyectos" / "61a-influx-por-lotes" / "include" /
     "pendientes.h").read_text(encoding="utf-8")
maximo = eval(re.search(r"MAXIMO = ([\d *]+);", h).group(1))
R["pend_kib"] = coma(maximo / 1024, 0) + " KiB"
R["pend_lineas"] = coma(maximo // bl, 0)
R["pend_horas"] = "≈ " + coma(maximo // bl * T / 3600, 1) + " h"
R["lote_ram"] = f"{LOTE * bl} B"

# --- Soluciones de los ejercicios ---------------------------------------
import statistics  # noqa: E402

R["e1_linea"] = linea("sala de estar",
                      {"planta": "1.ª", "sensor": "bme280,b"},
                      {"temp": 22.4, "n": 17,
                       "nota": 'abrió "ventana"'}, 1764766800)
R["e3_series_etiqueta"] = coma(25 * 61 * 3, 0)
R["e3_series_bien"] = str(25 * 4)
v5 = D.puntos_dia(25, 30, 6)
R["e5_dia"] = coma(v5, 0)
R["e5_anio"] = "≈ " + coma(v5 * 365 / 1e6, 1) + " millones"
R["e5_disco"] = "≈ " + coma(D.disco(25, 30, 6, 1, 365) / 1e6, 0) + \
    "–" + coma(D.disco(25, 30, 6, 3, 365) / 1e6, 0) + " MB"
for n in (1, 6, 60):
    R[f"e6_lote{n}"] = "≈ " + coma(D.trafico_dia(1, 10, bl, lote=n)
                                   / 1000, 0) + " kB"
lin = maximo // bl
R["e7_min_2s"] = "≈ " + coma(lin * 2 / 60, 0) + " min"
b60 = 60 * 3600 / 10 * bl
R["e7_lineas_60h"] = coma(60 * 3600 / 10, 0)
R["e7_bytes_60h"] = "≈ " + coma(b60 / 1024 / 1024, 2) + " MiB"
R["e7_particion"] = coma(0x160000 / 1024 / 1024, 2) + " MiB"
ventana = [21.0] * 29 + [25.0]
R["e13_media"] = coma(statistics.mean(ventana), 2) + " °C"
R["e13_desv"] = coma(statistics.stdev(ventana), 2) + " °C"
R["e13_mediana"] = coma(statistics.median(ventana), 1) + " °C"
mad = statistics.median([abs(x - 21.0) for x in ventana])
R["e13_mad"] = coma(mad, 1) + " °C"
R["e13_z_media"] = coma((25 - statistics.mean(ventana)) /
                        statistics.stdev(ventana), 1)

print(json.dumps(R, ensure_ascii=False))
