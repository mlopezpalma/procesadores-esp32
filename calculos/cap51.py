"""Cálculos del capítulo 51 (LoRa y LoRaWAN). Imprime un JSON {clave: texto ya formateado}.

Toda la física sale del módulo python/lora/aire.py, que las pruebas comparan con
los valores publicados de la calculadora de tiempo en el aire que enlaza TTN.
Hipótesis de cada bloque en los comentarios.
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "python"))
from lora import aire  # noqa: E402

F = 869.525e6          # canal de los proyectos 51a–51e
BW = 125e3
R = {}


def num(x: float, dec: int = 0) -> str:
    """Número con coma decimal y espacio fino de miles."""
    s = f"{x:,.{dec}f}".replace(",", " ").replace(".", ",")
    return s.replace("-", "−")


def ms(t_s: float, dec: int = 1) -> str:
    return f"{num(t_s * 1e3, dec)} ms"


# --- el chirp y el símbolo --------------------------------------------------
for sf in (7, 9, 12):
    R[f"ts_sf{sf}"] = ms(aire.duracion_simbolo(sf, BW), 3 if sf == 7 else 2 if sf == 9 else 1)
    R[f"chips_sf{sf}"] = num(2 ** sf)
R["pendiente_sf7"] = f"{num(BW / aire.duracion_simbolo(7, BW) / 1e6, 1)} MHz/s"   # BW/Ts = BW²/2^SF
R["pendiente_sf12"] = f"{num(BW / aire.duracion_simbolo(12, BW) / 1e6, 2)} MHz/s"
for sf in range(7, 13):
    R[f"rb_sf{sf}"] = f"{num(aire.tasa_bits(sf, BW, 1))} bit/s"
    R[f"gp_sf{sf}"] = f"{num(10 * math.log10(2 ** sf), 1)} dB"
for sf in (7, 12):
    # tras el «dechirp» y la FFT de 2^SF puntos, la energía del símbolo
    # cae en un solo bin: la SNR del bin es la del canal + 10·log₁₀(2^SF)
    R[f"snr_bin_sf{sf}"] = f"{num(aire.SNR_LIMITE_DB[sf] + 10 * math.log10(2 ** sf), 1)} dB"
    R[f"bin_sf{sf}"] = f"{num(BW / 2 ** sf, 1)} Hz"
R["ppm10_hz"] = f"{num(10e-6 * F / 1e3, 1)} kHz"
R["rb_sf7_250"] = f"{num(aire.tasa_bits(7, 250e3, 1))} bit/s"

# --- ruido y sensibilidad (SX1276, tabla 10 y 13) ---------------------------
R["ktb_1hz"] = f"{num(aire.piso_ruido_dbm(1), 1)} dBm/Hz"
R["ktb_125"] = f"{num(aire.piso_ruido_dbm(125e3), 1)} dBm"
R["ktb_250"] = f"{num(aire.piso_ruido_dbm(250e3), 1)} dBm"
nfs = [aire.figura_ruido_implicita_db(sf) for sf in range(7, 13)]
R["nf_min"] = f"{num(min(nfs), 1)}"
R["nf_max"] = f"{num(max(nfs), 1)} dB"
for sf in (7, 12):
    R[f"nf_sf{sf}"] = f"{num(aire.figura_ruido_implicita_db(sf), 1)} dB"
R["s_teor_sf7"] = f"{num(aire.sensibilidad_teorica_dbm(7, BW, 6), 1)} dBm"
R["s_teor_sf12"] = f"{num(aire.sensibilidad_teorica_dbm(12, BW, 6), 1)} dBm"
R["s_sx1262_sf12_bw125"] = "−137 dBm"

# --- tiempo en el aire --------------------------------------------------------
TABLA_PL = (10, 20, 50)
for sf in range(7, 13):
    for pl in TABLA_PL:
        R[f"toa_sf{sf}_{pl}"] = ms(aire.tiempo_en_aire_sx127x(pl, sf, BW), 1)
R["ldro_sf11"] = "sí" if aire.ldro_necesaria(11, BW) else "no"
R["ldro_sf10"] = "sí" if aire.ldro_necesaria(10, BW) else "no"
R["ts_sf11"] = ms(aire.duracion_simbolo(11, BW), 1)
R["ts_sf10"] = ms(aire.duracion_simbolo(10, BW), 1)
# ejemplo resuelto en el texto: 10 B a SF9, BW 125 kHz, CR 4/5
n9 = aire.simbolos_carga_sx127x(10, 9)
R["ej_nsim"] = num(n9)
R["ej_num"] = num(8 * 10 - 4 * 9 + 28 + 16)
R["ej_ceil"] = num(math.ceil((8 * 10 - 4 * 9 + 28 + 16) / (4 * 9)))
R["ej_tpre"] = ms((8 + 4.25) * aire.duracion_simbolo(9, BW), 2)
R["ej_tpay"] = ms(n9 * aire.duracion_simbolo(9, BW), 2)
R["ej_toa"] = ms(aire.tiempo_en_aire_sx127x(10, 9, BW), 2)
R["ej_toa_sx126x"] = ms(aire.tiempo_en_aire_sx126x(10, 9, BW), 2)
# cociente SF12/SF7 con 20 B
R["cociente_12_7"] = num(aire.tiempo_en_aire_sx127x(20, 12, BW) / aire.tiempo_en_aire_sx127x(20, 7, BW), 0)
# el ciclo de trabajo del 51a: trama «XXXX #123» de 10 B a SF9
t51a = aire.tiempo_en_aire_sx127x(10, 9, BW)
R["toa_51a"] = ms(t51a, 1)
R["toa_7b_ms"] = num(math.floor(aire.tiempo_en_aire_sx127x(7, 9, BW) * 1e3))
R["silencio_51a_1"] = f"{num(aire.espera_ciclo_trabajo(t51a, 0.01), 1)} s"
R["msg_hora_51a_1"] = num(aire.mensajes_por_hora(t51a, 0.01))
R["msg_hora_51a_10"] = num(aire.mensajes_por_hora(t51a, 0.10))
R["seg_hora_1"] = "36 s"
R["seg_hora_10"] = "360 s"
# 51b: tramas con 25 B de sobrecarga
R["sobrecarga_51b"] = "25 B"
R["toa_ack_51b"] = ms(aire.tiempo_en_aire_sx127x(25, 9, BW), 1)
R["toa_dat_51b"] = ms(aire.tiempo_en_aire_sx127x(25 + 24, 9, BW), 1)
R["espera_ack_51b"] = ms(aire.tiempo_en_aire_sx127x(25, 9, BW) + 0.1, 0)
peor = 3 * aire.tiempo_en_aire_sx127x(49, 9, BW) + 3 * aire.tiempo_en_aire_sx127x(25, 9, BW)
R["peor_51b"] = ms(peor, 0)
R["periodo_min_51b"] = f"{num(peor / 0.01, 0)} s"

# --- LoRaWAN: 5 B de aplicación + 13 B de cabeceras (MHDR, FHDR, FPort, MIC) --
PHY = 5 + 13
for sf in range(7, 13):
    t = aire.tiempo_en_aire_sx127x(PHY, sf, BW)
    R[f"lw_toa_sf{sf}"] = ms(t, 1)
    R[f"lw_dia_sf{sf}"] = num(math.floor(30 / t))
    R[f"lw_periodo_sf{sf}"] = f"{num(86400 / math.floor(30 / t) / 60, 1)} min"
R["lw_phy"] = f"{PHY} B"
t7, t12 = (aire.tiempo_en_aire_sx127x(PHY, s, BW) for s in (7, 12))
R["lw_aire_dia_10min_sf7"] = f"{num(144 * t7, 1)} s"
R["lw_aire_dia_10min_sf12"] = f"{num(144 * t12, 1)} s"
R["lw_ciclo_10min_sf12"] = f"{num(100 * t12 / 600, 2)} %"
# JSON en lugar de binario: {"t":21.37,"v":3.71,"n":42} son 27 B de aplicación
JSON_EJ = '{"t":21.37,"v":3.71,"n":42}'
t_json = aire.tiempo_en_aire_sx127x(len(JSON_EJ) + 13, 12, BW)
R["lw_json_toa_sf12"] = ms(t_json, 0)
R["lw_bin_toa_sf12"] = ms(t12, 0)

# --- normativa: e.r.p. frente a p.i.r.e. -------------------------------------
R["dbm_25mw"] = f"{num(10 * math.log10(25), 1)} dBm"
R["dbm_500mw"] = f"{num(10 * math.log10(500), 1)} dBm"
R["eirp_25mw"] = f"{num(10 * math.log10(25) + 2.15, 1)} dBm"
R["eirp_500mw"] = f"{num(10 * math.log10(500) + 2.15, 1)} dBm"
R["pt_max_25mw_3dbi"] = f"{num(10 * math.log10(25) + 2.15 - 3, 1)} dBm"

# --- balance del enlace ------------------------------------------------------
PT, GT, GR, CAB, MARGEN = 14, 2, 2, 1, 10      # dBm, dBi, dBi, dB de cables, dB
S9 = aire.SENSIBILIDAD_SX1276_DBM[125][9]
S12 = aire.SENSIBILIDAD_SX1276_DBM[125][12]
lam = aire.longitud_onda(F)
R["lambda"] = f"{num(lam * 100, 1)} cm"
R["fspl_1m"] = f"{num(aire.perdidas_espacio_libre_db(1, F), 1)} dB"
R["fspl_1km"] = f"{num(aire.perdidas_espacio_libre_db(1000, F), 1)} dB"
R["fspl_10km"] = f"{num(aire.perdidas_espacio_libre_db(10000, F), 1)} dB"
mapl9 = aire.balance_enlace_db(PT, GT, GR, S9, CAB) - MARGEN
mapl12 = aire.balance_enlace_db(PT, GT, GR, S12, CAB) - MARGEN
R["mapl_sf9"] = f"{num(mapl9, 0)} dB"
R["mapl_sf12"] = f"{num(mapl12, 0)} dB"
R["d_libre_sf9"] = f"{num(aire.distancia_espacio_libre(mapl9, F) / 1000, 0)} km"
R["d_libre_sf12"] = f"{num(aire.distancia_espacio_libre(mapl12, F) / 1000, 0)} km"
for n in (2.7, 3.5):
    k = str(n).replace(".", "")
    R[f"d_n{k}_sf9"] = f"{num(aire.distancia_exponente(mapl9, F, n) / 1000, 1)} km"
    R[f"d_n{k}_sf12"] = f"{num(aire.distancia_exponente(mapl12, F, n) / 1000, 1)} km"
R["factor_sf12_sf9_libre"] = num(10 ** ((mapl12 - mapl9) / 20), 1)
# SX1262 a 22 dBm frente al SX1276 a 14 dBm: 8 dB más
R["factor_sf12_sf9_n35"] = num(10 ** ((mapl12 - mapl9) / 35), 2)
R["area_2g4"] = num((2.437e9 / F) ** 2, 1)
R["s_sf12_w"] = f"{num(10 ** (aire.sensibilidad_teorica_dbm(12, BW, 6) / 10) * 1e-3 * 1e17, 0)}·10⁻¹⁷ W"
R["factor_8db_libre"] = num(10 ** (8 / 20), 1)
R["factor_8db_n35"] = num(10 ** (8 / 35), 2)

# --- Fresnel, curvatura y horizonte -----------------------------------------
for d in (1000, 2000, 10000):
    R[f"fresnel_{d // 1000}km"] = f"{num(aire.radio_fresnel(d / 2, d / 2, F), 1)} m"
    R[f"fresnel60_{d // 1000}km"] = f"{num(0.6 * aire.radio_fresnel(d / 2, d / 2, F), 1)} m"
R["bulto_10km"] = f"{num(aire.abultamiento_tierra(5000, 5000), 1)} m"
R["mastil_10km"] = f"{num(aire.altura_minima_mastiles(10000, F), 0)} m"
R["mastil_2km"] = f"{num(aire.altura_minima_mastiles(2000, F), 1)} m"
R["horizonte_2_2"] = f"{num(aire.horizonte_radio(2, 2) / 1000, 1)} km"
R["horizonte_30_2"] = f"{num(aire.horizonte_radio(30, 2) / 1000, 1)} km"
R["horizonte_1000_2"] = f"{num(aire.horizonte_radio(1000, 2) / 1000, 0)} km"

# --- pasarela de un canal y capacidad ----------------------------------------
R["p_un_canal"] = f"{num(100 / (8 * 6), 1)} %"
R["aloha_max"] = f"{num(100 / (2 * math.e), 1)} %"
# nodos que caben en un canal (ALOHA puro, carga G = 0,1) con 10 B a SF9 cada 10 min
G = 0.1
R["aloha_g01_exito"] = f"{num(100 * math.exp(-2 * G), 0)} %"
R["nodos_g01"] = num(G * 600 / t51a)

# --- soluciones de los ejercicios --------------------------------------------
R["s1_ts"] = ms(aire.duracion_simbolo(10, BW), 3)
R["s1_chips"] = num(2 ** 10)
R["s1_rb"] = f"{num(aire.tasa_bits(10, BW), 0)} bit/s"
n3 = 8 * 20 - 4 * 7 + 28 + 16
R["s3_num"] = num(n3)
R["s3_ceil"] = num(math.ceil(n3 / 28))
R["s3_nsim"] = num(aire.simbolos_carga_sx127x(20, 7))
R["s3_tpre"] = ms(12.25 * aire.duracion_simbolo(7, BW), 3)
R["s3_tpay"] = ms(aire.simbolos_carga_sx127x(20, 7) * aire.duracion_simbolo(7, BW), 3)
R["s3_toa"] = ms(aire.tiempo_en_aire_sx127x(20, 7, BW), 3)
R["s4_h15"] = num(math.floor(36 / 0.3707))
R["s4_h17"] = num(math.floor(360 / 0.3707))
erp5 = 14 + 5 - 2.15
R["s5_pire"] = f"{num(14 + 5, 0)} dBm"
R["s5_erp"] = f"{num(erp5, 2)} dBm"
R["s5_exceso"] = f"{num(erp5 - 10 * math.log10(25), 2)} dB"
R["s5_pt"] = f"{num(14 - (erp5 - 10 * math.log10(25)), 1)} dBm"
t6 = aire.tiempo_en_aire_sx127x(12 + 13, 10, BW)
R["s6_toa"] = ms(t6, 1)
R["s6_dia"] = num(math.floor(30 / t6))
R["s6_periodo"] = f"{num(86400 / math.floor(30 / t6) / 60, 1)} min"
m9 = 14 + 3 + 3 - 2 + 132 - 10
R["s9_mapl"] = f"{num(m9, 0)} dB"
R["s9_d"] = f"{num(10 ** ((m9 - 31.2) / 27) / 1000, 1)} km"
r9 = math.sqrt(0.345 * 2000 * 2000 / 4000)
R["s9_r"] = f"{num(r9, 1)} m"
R["s9_r60"] = f"{num(0.6 * r9, 1)} m"
b9 = 2000 * 2000 / (2 * 4 / 3 * 6.371e6)
R["s9_bulto"] = f"{num(b9, 2)} m"
R["s9_mastil"] = f"{num(0.6 * r9 + b9, 1)} m"
n10 = (-62 - (-101)) / (10 * math.log10(1000 / 100))
R["s10_n"] = num(n10, 1)
R["s10_rssi"] = f"{num(-101 - 10 * n10 * math.log10(2), 1)} dBm"
R["ts_sf11_250"] = ms(aire.duracion_simbolo(11, 250e3), 2)
R["ts_sf11_125"] = ms(aire.duracion_simbolo(11, BW), 2)
t12 = aire.tiempo_en_aire_sx127x(10, 12, BW)
R["s12_toa"] = ms(t12, 0)
R["s12_silencio"] = f"{num(aire.espera_ciclo_trabajo(t12, 0.01), 1)} s"
R["s12_periodo"] = f"{num(t12 / 0.01, 0)} s"
import struct  # noqa: E402
t13, mv13, n13, h13, p13 = struct.unpack(">hHBBH", bytes.fromhex("FB2E0E8009652794"))
R["s13_t"] = f"{num(t13 / 100, 2)} °C"
R["s13_v"] = f"{num(mv13 / 1000, 3)} V"
R["s13_n"] = num(n13)
R["s13_h"] = f"{num(h13 / 2, 1)} %"
R["s13_p"] = f"{num(p13 / 10, 1)} hPa"

print(json.dumps(R, ensure_ascii=False))
