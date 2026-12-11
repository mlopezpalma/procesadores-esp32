"""Capítulo 46 — BLE avanzado.

Imprime un único JSON {clave: texto ya formateado} que el capítulo
cita con {=cap46.clave}. Los modelos están en python/ble/enlace.py y
python/ble/rssi.py.

Hipótesis y fuentes:
- Corrientes del ESP32-C6 (hoja de datos v1.6, tabla 5-8, ciclo del
  100 %): TX LE a 0 dBm 130 mA; deep sleep 7 µA (variantes.json).
- Sensibilidad LE típica (hojas de datos, tablas 6-12 a 6-15):
  ESP32-C6 1M −98,5, 2M −95,5, 125k −106,0, 500k −102,0 dBm;
  ESP32-S3 1M −97,5, 2M −93,5, 125k −104,5, 500k −101 dBm.
- Despertar de deep sleep hasta tener la radio anunciando: 200 ms a
  50 mA. SUPUESTO, pendiente de medir en placa con 46i.
- Pila de 1000 mAh ideal (supuesta): sin autodescarga ni caída de
  tensión.
- RSSI: modelo log-distancia con A = −59 dBm (valor de calibración
  habitual de iBeacon, el de 46c) y σ supuesta de 4 a 6 dB.
"""
import json
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "python"))

from ble import enlace, rssi  # noqa: E402


def coma(x, dec=1):
    return f"{x:.{dec}f}".replace(".", ",")


def miles(x, dec=0):
    t = f"{x:,.{dec}f}".replace(",", " ")
    return t.replace(".", ",")


out = {}
I_TX = 130.0       # mA
SLEEP = 7.0        # µA
Q_DESP = 200 * 50  # µC = ms·mA: despertar supuesto
CAP = 1000         # mAh supuestos

# --- Anuncio lento: carga de la radio por evento (3 canales, 31 B) ---
q_ev = enlace.evento_anuncio_us(31) * I_TX / 1000      # µC
out["q_anuncio"] = f"≈ {coma(q_ev, 0)} µC"
out["q_desp"] = f"{miles(Q_DESP)} µC"
out["q_desp_ms"] = "200 ms a 50 mA"
for t in (1, 10, 60):
    # (a) siempre despierto anunciando: solo radio, cota inferior
    out[f"radio_{t}s"] = f"≈ {coma(q_ev / t, 1)} µA"
    # (b) deep sleep + despertar + 3 eventos de anuncio
    i = enlace.corriente_media_ua(Q_DESP + 3 * q_ev, t, SLEEP)
    out[f"ciclo_{t}s"] = (f"≈ {coma(i / 1000, 2)} mA" if i >= 1000
                          else f"≈ {coma(i, 0)} µA")
    out[f"dias_{t}s"] = f"≈ {miles(enlace.autonomia_dias(CAP, i))} días"
out["frac_desp"] = (
    f"≈ {coma(Q_DESP / (Q_DESP + 3 * q_ev) * 100, 0)} %")
i_ano = CAP * 1000 / (365 * 24)
out["i_ano"] = f"≈ {coma(i_ano, 0)} µA"
out["t_ano"] = f"≈ {coma((Q_DESP + 3 * q_ev) / (i_ano - SLEEP), 0)} s"

# --- RSSI ---
out["fspl1"] = f"≈ {coma(rssi.perdidas_espacio_libre_db(1.0), 1)} dB"
out["a_teo"] = f"≈ −{coma(rssi.perdidas_espacio_libre_db(1.0), 1)} dBm"
for s, n in ((4, 2), (6, 2), (6, 3)):
    out[f"f_{s}_{n}"] = f"≈ {coma(rssi.factor_error(s, n), 2)}"
out["f_6_2_k9"] = f"≈ {coma(rssi.factor_error(6, 2, 9), 2)}"
sim = rssi.simular([1, 2, 4, 8], -59, 2.0, 6.0, muestras=20000)
for i, d in enumerate((1, 2, 4, 8)):
    out[f"sim{d}_p10"] = f"≈ {coma(sim['p10'][i], 1)} m"
    out[f"sim{d}_p90"] = f"≈ {coma(sim['p90'][i], 1)} m"
d = rssi.distancia(-71, -59, 2.0)
out["e5_n2"] = f"≈ {coma(float(d), 2)} m"
out["e5_n25"] = f"≈ {coma(float(rssi.distancia(-71, -59, 2.5)), 2)} m"

# --- Alcance relativo por sensibilidad (espacio libre y n = 3) ---
SENS = {"C6": {"1M": -98.5, "2M": -95.5, "S8": -106.0, "S2": -102.0},
        "S3": {"1M": -97.5, "2M": -93.5, "S8": -104.5, "S2": -101.0}}
for chip, s in SENS.items():
    for phy in ("2M", "S2", "S8"):
        g = s["1M"] - s[phy]
        out[f"g_{chip}_{phy}"] = f"{coma(abs(g), 1)} dB"
        for n in (2, 3):
            r = 10 ** (g / (10 * n))
            out[f"r_{chip}_{phy}_{n}"] = f"≈ {coma(r, 2)}"

# --- Tiempos en el aire: 100 B en 1M frente a Coded S=8 ---
t1 = enlace.tiempo_paquete_us(110, "1M")
t8 = enlace.tiempo_paquete_us(110, "S8")
out["t110_1m"] = f"{miles(t1)} µs"
out["t110_s8"] = f"{miles(t8)} µs"
out["t110_ratio"] = f"≈ {coma(t8 / t1, 1)}"

# --- Caudal ---
for ms in (7.5, 15, 30):
    for phy in ("1M", "2M"):
        c = enlace.caudal_kbit_s(ms, 247, 251, phy)
        clave = f"c_{str(ms).replace('.', '_')}_{phy}"
        out[clave] = f"≈ {coma(c, 0)} kbit/s"
c0 = enlace.caudal_kbit_s(7.5, 23, 27, "1M")
out["c_sin_dle"] = f"≈ {coma(c0, 0)} kbit/s"
c8 = enlace.caudal_kbit_s(30, 247, 251, "S8")
out["c_s8_30"] = f"≈ {coma(c8, 0)} kbit/s"
out["c_s8_75"] = f"{coma(enlace.caudal_kbit_s(7.5, 247, 251, 'S8'), 0)}"
out["t_253_s8"] = f"{miles(enlace.tiempo_paquete_us(253, 'S8'))} µs"
out["t_253_1m"] = f"{miles(enlace.tiempo_paquete_us(253, '1M'))} µs"
out["t_253_2m"] = f"{miles(enlace.tiempo_paquete_us(253, '2M'))} µs"
par = (enlace.tiempo_paquete_us(253) + enlace.tiempo_paquete_us(2)
       + 2 * enlace.T_IFS_US)
out["par_1m"] = f"{miles(par)} µs"
out["pares_75"] = str(math.floor(7500 / par))
out["e9_pares_15"] = str(math.floor(15000 / par))

# --- Dos núcleos (46k) ---
out["k_bytes_s"] = f"{1000 * 2} B/s"
out["k_kbit"] = f"{coma(1000 * 2 * 8 / 1000, 0)} kbit/s"
out["k_notif"] = f"{1000 // 100} por segundo"
out["k_mtu"] = f"{100 * 2 + 3} B"

# --- Pulso (46a) ---
out["rr_70"] = f"{round(60 / 70 * 1024)}"
out["rr_70_s"] = f"≈ {coma(60 / 70, 3)} s"

# --- Ejercicios ---
out["e7_rr"] = f"≈ {coma(0x0360 / 1024, 3)} s"
out["e6_k4"] = f"≈ {coma(rssi.factor_error(6, 2, 4), 2)}"
out["e11_t"] = out["t_ano"]
t_doble = (2 * Q_DESP + 3 * q_ev) / (i_ano - SLEEP)
out["e11_doble"] = f"≈ {coma(t_doble, 0)} s"
out["e13_4k_kbit"] = f"{coma(4000 * 2 * 8 / 1000, 0)} kbit/s"
out["e13_4k_notif"] = f"{4000 // 100} por segundo"
out["e8_60"] = out["ciclo_60s"]

print(json.dumps(out, ensure_ascii=False, indent=1))
