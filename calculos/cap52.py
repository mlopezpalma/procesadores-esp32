"""Cálculos del capítulo 52 (Meshtastic). Imprime un JSON {clave: texto ya formateado}.

Reutiliza la física del capítulo 51 (python/lora/aire.py) y los parámetros del
firmware 2.7.26 recogidos en python/malla/presets.py e inundacion.py.
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "python"))
from lora import aire  # noqa: E402
from malla import inundacion, presets  # noqa: E402
from malla.protocolo import hash_canal  # noqa: E402

R = {}


def num(x: float, dec: int = 0) -> str:
    return f"{x:,.{dec}f}".replace(",", " ").replace(".", ",").replace("-", "−")


def ms(t: float, dec: int = 0) -> str:
    return f"{num(t * 1e3, dec)} ms"


MSG = 40          # bytes de Data cifrado en un mensaje de texto corto (hipótesis)
for p, (bw, sf, cr) in presets.PRESETS.items():
    k = p.lower()
    R[f"{k}_toa"] = ms(presets.tiempo_en_aire(p, MSG))
    R[f"{k}_rb"] = f"{num(presets.tasa(p))} bit/s"
    R[f"{k}_s"] = f"{num(aire.sensibilidad_teorica_dbm(sf, bw * 1e3, 6), 0)} dBm"
    R[f"{k}_canales"] = num(presets.canales(presets.EU_868, p))
    R[f"{k}_ranura"] = ms(presets.ranura_ms(p) / 1e3, 1)

LF = "LongFast"
R["lf_frecuencia"] = f"{num(presets.frecuencia_canal(presets.EU_868, LF), 3)} MHz"
R["lf_simbolo"] = ms(aire.duracion_simbolo(11, 250e3), 2)
R["lf_preambulo"] = ms((16 + 4.25) * aire.duracion_simbolo(11, 250e3), 0)
R["lf_toa_max"] = ms(presets.tiempo_en_aire(LF, 255 - 16))
R["lf_toa_10"] = ms(presets.tiempo_en_aire(LF, 10))
R["cociente_ls_sf"] = num(presets.tiempo_en_aire("LongSlow", MSG) / presets.tiempo_en_aire("ShortFast", MSG), 0)
R["dif_s_ls_sf"] = f"{num(aire.sensibilidad_teorica_dbm(7, 250e3, 6) - aire.sensibilidad_teorica_dbm(12, 125e3, 6), 0)} dB"
R["factor_dist_ls_sf_n27"] = num(10 ** ((aire.sensibilidad_teorica_dbm(7, 250e3, 6)
                                        - aire.sensibilidad_teorica_dbm(12, 125e3, 6)) / 27), 1)
R["hash_longfast"] = num(hash_canal("LongFast", b"\x01"))
R["hash_mediumslow"] = num(hash_canal("MediumSlow", b"\x01"))

# --- espera antes de retransmitir (getTxDelayMsecWeighted) -------------------
ran = presets.ranura_ms(LF) / 1e3
R["lf_ranura_ms"] = ms(ran, 1)
R["cw_snr_m20"] = num(inundacion.ventana(-20))
R["cw_snr_10"] = num(inundacion.ventana(10))
R["cliente_min"] = ms(2 * 8 * ran)
R["cliente_max_lejos"] = ms(2 * 8 * ran + 2 ** inundacion.ventana(-20) * ran)
R["cliente_max_cerca"] = ms(2 * 8 * ran + 2 ** inundacion.ventana(10) * ran)
R["router_max"] = ms(2 * inundacion.ventana(10) * ran)

# --- saltos y latencia de un mensaje con hop_limit 3 -------------------------
t = presets.tiempo_en_aire(LF, MSG)
R["lat_4_enlaces_min"] = f"{num(4 * t + 3 * 2 * 8 * ran, 1)} s"
R["lat_4_enlaces_max"] = f"{num(4 * t + 3 * (2 * 8 * ran + 2 ** 8 * ran), 1)} s"

# --- capacidad del canal ------------------------------------------------------
# Por defecto (Default.h): posición y telemetría cada 60 min, NodeInfo cada 3 h
POR_HORA = 1 + 1 + 1 / 3
R["msg_hora_nodo"] = num(POR_HORA, 2)
TAM = 50                               # bytes medios de un paquete rutinario (hipótesis)
ta = presets.tiempo_en_aire(LF, TAM)
R["toa_rutina"] = ms(ta)
for n, k in ((20, 20), (60, 60)):
    for rel in (1, 4):
        uso = n * POR_HORA * rel * ta / 3600
        R[f"uso_n{k}_r{rel}"] = f"{num(100 * uso, 1)} %"
# tráfico que puede retransmitir un nodo: N·mensajes/h·t_aire frente a su límite
for ciclo, k in ((0.10, "10"), (0.05, "5"), (0.01, "1")):
    R[f"nmax_{k}"] = num(math.floor(ciclo * 3600 / (POR_HORA * ta)))
R["chat_10"] = num(math.floor(0.10 * 3600 / presets.tiempo_en_aire(LF, MSG)))
R["chat_1"] = num(math.floor(0.01 * 3600 / presets.tiempo_en_aire(LF, MSG)))
R["chat_1_mf"] = num(math.floor(0.01 * 3600 / presets.tiempo_en_aire("MediumFast", MSG)))

# --- alcance de un nodo LongFast y ubicación de los routers ------------------
F = presets.frecuencia_canal(presets.EU_868, LF) * 1e6
S = aire.sensibilidad_teorica_dbm(11, 250e3, 6)
mapl = aire.balance_enlace_db(22, 2, 2, S) - 10
R["lf_mapl"] = f"{num(mapl, 0)} dB"
R["lf_d_n27"] = f"{num(aire.distancia_exponente(mapl, F, 2.7) / 1000, 1)} km"
R["lf_d_n35"] = f"{num(aire.distancia_exponente(mapl, F, 3.5) / 1000, 1)} km"
R["lf_d_libre"] = f"{num(aire.distancia_espacio_libre(mapl, F) / 1000, 0)} km"
R["horiz_15_15"] = f"{num(aire.horizonte_radio(1.5, 1.5) / 1000, 1)} km"
R["horiz_30_15"] = f"{num(aire.horizonte_radio(30, 1.5) / 1000, 1)} km"
R["horiz_600_15"] = f"{num(aire.horizonte_radio(600, 1.5) / 1000, 0)} km"
R["fresnel_5km"] = f"{num(aire.radio_fresnel(2500, 2500, F), 1)} m"
R["fresnel60_5km"] = f"{num(0.6 * aire.radio_fresnel(2500, 2500, F), 1)} m"
R["fresnel_extremo_5km"] = f"{num(aire.radio_fresnel(100, 4900, F), 1)} m"
R["erp_27"] = "500 mW"
R["eirp_27"] = f"{num(27 + 2.15, 1)} dBm"

# --- el NTC del proyecto 52a ---------------------------------------------------
R25, BETA, RF, VCC = 10e3, 3950.0, 10e3, 3300.0


def t_ntc(mv: float) -> float:
    r = RF * mv / (VCC - mv)
    return 1 / (1 / 298.15 + math.log(r / R25) / BETA) - 273.15


R["ntc_v25"] = f"{num(VCC * R25 / (R25 + RF), 0)} mV"
R["ntc_t2000"] = f"{num(t_ntc(2000), 1)} °C"
R["ntc_r2000"] = f"{num(RF * 2000 / (VCC - 2000) / 1e3, 2)} kΩ"


def v_ntc(t_c: float) -> float:
    """Tensión del divisor: NTC abajo, R fija arriba: V = Vcc·Rntc/(Rf + Rntc)."""
    r = R25 * math.exp(BETA * (1 / (t_c + 273.15) - 1 / 298.15))
    return VCC * r / (RF + r)


R["ntc_pend"] = f"{num(abs(v_ntc(26) - v_ntc(24)) / 2, 1)} mV/°C"
R["ntc_v0"] = f"{num(v_ntc(0), 0)} mV"
R["ntc_v50"] = f"{num(v_ntc(50), 0)} mV"
R["ntc_i"] = f"{num(3.3 / 20e3 * 1e6, 0)} µA"
R["ntc_p"] = f"{num((3.3 / 20e3) ** 2 * 10e3 * 1e3, 2)} mW"
R["uart_car"] = f"{num(10 / 38400 * 1e6, 0)} µs"
R["uart_msg"] = ms(20 * 10 / 38400, 1)

# --- soluciones de los ejercicios --------------------------------------------
from malla import protocolo as P  # noqa: E402

c2 = P.Cabecera(P.DIFUSION, 0x0000ABCD, 0x00000102, 3, False, False, 3, 8,
                0, 0xCD)
R["s2_hex"] = " ".join(f"{b:02x}" for b in c2.a_bytes())
c3 = P.Cabecera(1, 2, 3, 1, True, False, 3, 0)
R["s3_flags"] = f"0x{c3.a_bytes()[12]:02x}"
R["s3_flags_bin"] = format(c3.a_bytes()[12], "08b")
cw15, cw8 = inundacion.ventana(-15), inundacion.ventana(8)
R["s4_cw_m15"] = num(cw15)
R["s4_cw_8"] = num(cw8)
R["s4_media_m15"] = ms((2 * 8 + (2 ** cw15 - 1) / 2) * ran)
R["s4_media_8"] = ms((2 * 8 + (2 ** cw8 - 1) / 2) * ran)
# ejercicio 7: 10 B de Data + 16 de cabecera con LongFast
pl7 = 26
num7 = 8 * pl7 + 16 - 4 * 11 + 8 + 20
R["s7_num"] = num(num7)
R["s7_ceil"] = num(math.ceil(num7 / 44))
nsim7 = 16 + 4.25 + 8 + math.ceil(num7 / 44) * 5
R["s7_nsim"] = num(nsim7, 2)
R["s7_toa"] = ms(nsim7 * aire.duracion_simbolo(11, 250e3), 1)
R["s8_f0"] = f"{num(presets.frecuencia_canal(presets.EU_868, 'LongSlow', 0), 4)} MHz"
R["s8_f1"] = f"{num(presets.frecuencia_canal(presets.EU_868, 'LongSlow', 1), 4)} MHz"
u9 = 40 * POR_HORA * 3 * ta / 3600
u9b = 60 * 3 * presets.tiempo_en_aire(LF, MSG) / 3600
u9c = 40 * (POR_HORA / 2) * 3 * ta / 3600
R["s9_fondo"] = f"{num(100 * u9, 1)} %"
R["s9_texto"] = f"{num(100 * u9b, 1)} %"
R["s9_total"] = f"{num(100 * (u9 + u9b), 1)} %"
R["s9_aloha"] = f"{num(100 * math.exp(-2 * (u9 + u9b)), 0)} %"
R["s9_mitad"] = f"{num(100 * (u9c + u9b), 1)} %"
R["s9_mf"] = f"{num(100 * (u9 + u9b) * presets.tiempo_en_aire('MediumFast', 50) / ta, 1)} %"
d10 = 8000
R["s10_horiz"] = R["horiz_30_15"]
R["s10_r"] = f"{num(math.sqrt(0.345 * (d10 / 2) ** 2 / d10), 1)} m"
r10 = math.sqrt(0.345 * (d10 / 2) ** 2 / d10)
R["s10_recta"] = f"{num((30 + 1.5) / 2, 2)} m"
R["s10_60"] = f"{num(0.6 * r10, 1)} m"
R["s10_bulto"] = f"{num((d10 / 2) ** 2 / (2 * 4 / 3 * 6.371e6), 2)} m"
txt = P.Data(portnum=1, payload=b"T=21.4 C n=12").ByteSize()
R["s11_bytes"] = f"{txt} B"
t11 = presets.tiempo_en_aire(LF, txt)
R["s11_toa"] = ms(t11)
R["s11_ahorro"] = f"{num(44 * t11, 1)} s"
r13 = "encendido 86400s, 49 mensajes"
R["s13_car"] = num(len(r13))
R["s13_ms"] = ms(len(r13) * 10 / 38400, 1)

print(json.dumps(R, ensure_ascii=False))
