"""Capítulo 78 — números calculados del rastreador GPS por LoRa.

Hipótesis (las del texto):
- Carga útil de 11 bytes (rastreador/carga.py); LoRaWAN añade 13 bytes de cabecera MAC y MIC
  (capítulo 51): 24 bytes en el aire. En punto a punto, 2 bytes de identificador: 13 bytes.
- Tiempo en el aire con la fórmula del SX1261/2 (lora/aire.py): BW 125 kHz, CR 4/5,
  preámbulo de 8, cabecera explícita y CRC.
- Corrientes de rastreador/energia.py (Consumos): las de hoja de datos llevan su fuente allí.
- Perfil del día (energia.Perfil): 2 h en movimiento; despertar y envío cada 60 s en
  movimiento; parado, despertar cada 300 s y latido cada 900 s.
- Batería de una celda 18650 de 3000 mAh (supuesto), 80 % aprovechable.
Imprime un único JSON {clave: texto ya formateado}.
"""
import json
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "python"))

from gps.geo import distancia_haversine  # noqa: E402
from lora.aire import duracion_simbolo, mensajes_por_hora, tiempo_en_aire_sx126x  # noqa: E402
from rastreador import energia as E  # noqa: E402
from rastreador import planificador as PL  # noqa: E402
from rastreador import simulacion as S  # noqa: E402
from rastreador.geovalla import distancia_local  # noqa: E402


def es(x, dec=1):
    return f"{x:.{dec}f}".replace(".", ",").replace("-", "−")


def ms(x):
    return f"{es(x * 1e3, 1 if x < 1 else 0)} ms"


r = {}
LAT = S.CASA[0]
# --- Carga útil ------------------------------------------------------------------------------
paso_lat = distancia_haversine(0, 0, 90 / 2 ** 23, 0)
r["paso_lat"] = f"≈ {es(paso_lat, 2)} m"
r["paso_lon_ecuador"] = f"≈ {es(2 * paso_lat, 2)} m"
r["paso_lon_aqui"] = f"≈ {es(2 * paso_lat * math.cos(math.radians(LAT)), 2)} m"
r["lat_casa"] = f"{es(LAT, 1)}°"
ejemplo = '{"lat":41.38712,"lon":2.16999,"alt":35,"v":5,"bat":3.71,"fix":1,"fuera":1,"sats":9}'
r["json_bytes"] = f"{len(ejemplo)} B"
r["phy_lw"] = f"{11 + 13} B"
r["phy_p2p"] = f"{11 + 2} B"
r["bat_paso"] = "10 mV"

# --- Tiempo en el aire ----------------------------------------------------------------------
toa = {sf: tiempo_en_aire_sx126x(24, sf, 125e3) for sf in range(7, 13)}
toa_json = {sf: tiempo_en_aire_sx126x(len(ejemplo) + 13, sf, 125e3) for sf in (7, 12)}
for sf, t in toa.items():
    r[f"toa_sf{sf}"] = ms(t)
    r[f"silencio_sf{sf}"] = f"{es(t * 99, 1)} s"
    r[f"hora_sf{sf}"] = str(mensajes_por_hora(t, 0.01))
    r[f"dia_ttn_sf{sf}"] = str(int(30 // t))
    r[f"periodo_ttn_sf{sf}"] = f"{es(86400 / (25 // t if t < 25 else 1), 0)} s"
    r[f"envios_cubo_sf{sf}"] = str(int(25 // t))
r["toa_json_sf12"] = ms(toa_json[12])
r["toa_json_sf7"] = ms(toa_json[7])
r["toa_p2p_sf9"] = ms(tiempo_en_aire_sx126x(13, 9, 125e3))
r["ts_sf12"] = f"{es(duracion_simbolo(12, 125e3) * 1e3, 1)} ms"

# --- Cuota de TTN y cubo de fichas ---------------------------------------------------------
reg = PL.Reglas()
r["cubo_relleno"] = f"{es(reg.cuota_dia_ms / 1000, 0)} s/día"
r["cubo_max"] = f"{es(reg.cubo_max_ms / 1000, 0)} s"
r["cubo_peor"] = f"{es((reg.cuota_dia_ms + reg.cubo_max_ms) / 1000, 0)} s"
r["cubo_ritmo"] = f"≈ {es(reg.cuota_dia_ms / 86400, 3)} ms por segundo"
# envíos que pide el perfil del día y aire que gastarían
perfil = E.Perfil()
n_env = perfil.horas_mov * 3600 / perfil.t_env_mov + (24 - perfil.horas_mov) * 3600 / perfil.t_env_parado
r["envios_dia"] = f"{n_env:.0f}"
for sf in (7, 9, 12):
    r[f"aire_pedido_sf{sf}"] = f"{es(n_env * toa[sf], 1)} s"

# --- Un día simulado -----------------------------------------------------------------------
for sf in (7, 9, 12):
    t_ms = round(toa[sf] * 1000)
    ev = S.simular(t_ms, 86400)
    env = [e for e in ev if e["envio"]]
    r[f"sim_desp_sf{sf}"] = str(len(ev))
    r[f"sim_env_sf{sf}"] = str(len(env))
    r[f"sim_aire_sf{sf}"] = f"{es(S.aire_maximo_24h(ev, t_ms), 1)} s"
    cruce = next(t for t in range(8 * 3600, 9 * 3600) if distancia_local(*S.CASA, *S.ruta_ejemplo(t)) > 320)
    alarma = next(e["t"] for e in ev if e["alarma"])
    r[f"sim_retraso_alarma_sf{sf}"] = (f"{alarma - cruce} s" if alarma - cruce < 600
                                       else f"≈ {es((alarma - cruce) / 60, 0)} min")
    r[f"sim_cuota_sf{sf}"] = str(sum(e["motivo"] == "cuota" for e in ev))
r["cruce_m"] = "320 m"

# --- Energía -------------------------------------------------------------------------------
c = E.Consumos()
r["i_reposo"] = f"≈ {es(E.reposo(c) * 1e6, 1)} µA"
r["i_divisor"] = f"≈ {es(c.i_divisor * 1e6, 1)} µA"
r["i_divisor_100k"] = f"≈ {es(4.2 / 200e3 * 1e6, 0)} µA"
r["tau_divisor"] = f"{es(0.5e6 * 100e-9 * 1e3, 0)} ms"
r["q_despertar"] = f"≈ {es(E.carga_despertar(c) * 1e3, 0)} mA·s"
r["q_envio_sf7"] = f"≈ {es(E.carga_envio(c, toa[7]) * 1e3, 0)} mA·s"
r["q_envio_sf12"] = f"≈ {es(E.carga_envio(c, toa[12]) * 1e3, 0)} mA·s"
r["q_tx_sf7"] = f"≈ {es((c.i_cpu + c.i_tx) * toa[7] * 1e3, 1)} mA·s"
r["q_tx_sf12"] = f"≈ {es((c.i_cpu + c.i_tx) * toa[12] * 1e3, 0)} mA·s"
r["q_rx"] = f"≈ {es((c.i_cpu * c.t_espera_rx + c.i_rx * c.t_rx) * 1e3, 0)} mA·s"
r["q_gps"] = f"≈ {es((c.i_cpu + c.i_gps_adq) * c.t_fix * 1e3, 0)} mA·s"
for clave, kw in (("sf7", dict(toa_s=toa[7])), ("sf9", dict(toa_s=toa[9])), ("sf12", dict(toa_s=toa[12]))):
    m = E.corriente_media(c, perfil, **kw)
    r[f"i_media_{clave}"] = f"≈ {es(m['media'] * 1e3, 2)} mA"
    r[f"dias_{clave}"] = f"≈ {es(E.autonomia_dias(3000, m['media']), 0)} días"
    r[f"frac_desp_{clave}"] = f"≈ {es(100 * m['frac_despertar'], 0)} %"
    r[f"frac_env_{clave}"] = f"≈ {es(100 * m['frac_envio'], 0)} %"
    r[f"frac_rep_{clave}"] = f"≈ {es(100 * m['frac_reposo'], 1)} %"
    if clave == "sf7":
        r["desp_dia"] = f"{m['despertares']:.0f}"
        r["t_despierto_h"] = f"≈ {es(m['t_despierto'] / 3600, 2)} h"
p2p = E.corriente_media(c, E.Perfil(lorawan=False), tiempo_en_aire_sx126x(13, 9, 125e3))
r["i_media_p2p"] = f"≈ {es(p2p['media'] * 1e3, 2)} mA"
r["dias_p2p"] = f"≈ {es(E.autonomia_dias(3000, p2p['media']), 0)} días"
for tf in (1.0, 10.0):
    cc = E.Consumos(t_fix=tf)
    m = E.corriente_media(cc, perfil, toa[7])
    r[f"dias_fix{int(tf)}"] = f"≈ {es(E.autonomia_dias(3000, m['media']), 0)} días"
siempre = 0.030 + c.i_cpu * 0   # GPS siguiendo continuamente (hoja: 30 mA) y ESP32 dormido
r["i_gps_continuo"] = "30 mA"
r["dias_gps_continuo"] = f"≈ {es(3 * 0.8 / siempre / 24, 1)} días"
r["anios_solo_reposo"] = f"≈ {es(3 * 0.8 / E.reposo(c) / 24 / 365, 1)} años"
mas_lento = E.Perfil(t_desp_parado=900)
m = E.corriente_media(c, mas_lento, toa[7])
r["dias_parado900"] = f"≈ {es(E.autonomia_dias(3000, m['media']), 0)} días"

# --- Geovalla ------------------------------------------------------------------------------
lat2 = LAT + math.degrees(5000 * math.cos(math.radians(45)) / 6_371_000)
lon2 = S.CASA[1] + math.degrees(5000 * math.sin(math.radians(45)) / 6_371_000 / math.cos(math.radians(LAT)))
h = distancia_haversine(*S.CASA, lat2, lon2)
r["err_equi_5km"] = f"≈ {es(abs(distancia_local(*S.CASA, lat2, lon2) - h) * 100, 1)} cm"
r["paso_cubo_ejemplo"] = r["cubo_ritmo"]
r["paso_lat_grados"] = f"≈ {es(90 / 2 ** 23 * 1e5, 2)}·10⁻⁵ grados"
r["frac_gps_reposo"] = f"≈ {es(100 * c.i_gps_reserva / E.reposo(c), 0)} %"
r["divisor100k_veces"] = f"{es(4.2 / 200e3 / c.i_chip_dormido, 0)}"

# --- Soluciones de los ejercicios -------------------------------------------------------------
r["e1_lon60"] = f"≈ {es(2 * paso_lat * math.cos(math.radians(60)), 2)} m"
r["e1_bits_lat"] = str(math.ceil(math.log2(math.pi * 6_371_000 / 0.1)))
r["e1_bits_lon"] = str(math.ceil(math.log2(2 * math.pi * 6_371_000 / 0.1)))
r["e1_toa_26"] = ms(tiempo_en_aire_sx126x(26, 9, 125e3))
r["e1_mas"] = ms(tiempo_en_aire_sx126x(26, 9, 125e3) - toa[9])
r["e2_silencio10"] = f"{es(toa[9] * 9, 2)} s"
r["e2_hora10"] = str(mensajes_por_hora(toa[9], 0.10))
r["e3_seguidos"] = str(int(5 // toa[12]))
r["e3_media_min"] = f"≈ {es(toa[12] / (25 / 86400) / 60, 0)} min"
q = 45e-6 * 86400 + 384 * 0.194 + 208 * 0.065
r["e4_i"] = f"≈ {es(q / 86400 * 1e3, 2)} mA"
r["e4_dias"] = f"≈ {es(2.4 / (q / 86400) / 24, 0)} días"
r["e4_f_rep"] = f"≈ {es(100 * 45e-6 * 86400 / q, 1)} %"
r["e4_f_desp"] = f"≈ {es(100 * 384 * 0.194 / q, 0)} %"
r["e4_f_env"] = f"≈ {es(100 * 208 * 0.065 / q, 0)} %"
q5 = q - 384 * 0.062
r["e5_dias_gps"] = f"≈ {es(2.4 / (q5 / 86400) / 24, 0)} días"
ahorro_sf = 208 * (E.carga_envio(c, toa[9]) - E.carga_envio(c, toa[7]))
r["e5_ahorro_gps"] = f"≈ {es(384 * 0.062, 1)} A·s/día"
r["e5_ahorro_sf"] = f"≈ {es(ahorro_sf, 1)} A·s/día"
r["e6_max"] = f"≈ {es(toa[12] * 99 + 60, 0)} s"
pl = 3 + 4 * 8
t_grupo = tiempo_en_aire_sx126x(pl + 13, 9, 125e3)
r["e8_pl"] = f"{pl} B"
r["e8_toa"] = ms(t_grupo)
r["e8_toa4"] = ms(4 * toa[9])
r["e8_q"] = f"≈ {es(E.carga_envio(c, t_grupo) * 1e3, 0)} mA·s"
r["e8_q4"] = f"≈ {es(4 * E.carga_envio(c, toa[9]) * 1e3, 0)} mA·s"
c9 = E.Consumos(i_regulador=c.i_regulador + 10e-6)
m9 = E.corriente_media(c9, E.Perfil(t_desp_parado=900), toa[7])
r["e9_i"] = f"≈ {es(m9['media'] * 1e3, 2)} mA"
r["e9_dias"] = f"≈ {es(E.autonomia_dias(3000, m9['media']), 0)} días"
c10 = E.Consumos(i_chip_dormido=5e-6)
m10 = E.corriente_media(c10, perfil, toa[7])
r["e10_dias_c3"] = f"≈ {es(E.autonomia_dias(3000, m10['media']), 1)} días"
r["e10_dias_s3"] = f"≈ {es(E.autonomia_dias(3000, E.corriente_media(c, perfil, toa[7])['media']), 1)} días"
colmena = E.Perfil(horas_mov=0, t_desp_parado=1800, t_env_parado=6 * 3600)
m11 = E.corriente_media(c, colmena, toa[12])
r["e11_i"] = f"≈ {es(m11['media'] * 1e6, 0)} µA"
r["e11_dias"] = f"≈ {es(E.autonomia_dias(3000, m11['media']), 0)} días"
i_mesh = 0.0046 + 0.001
r["e12_i"] = f"≈ {es(i_mesh * 1e3, 1)} mA"
r["e12_dias"] = f"≈ {es(2.4 / i_mesh / 24, 0)} días"

print(json.dumps(r, ensure_ascii=False))
