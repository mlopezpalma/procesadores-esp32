"""Capítulo 23 — GPS y otros sensores: números del capítulo.

Imprime un único JSON {clave: texto ya formateado} que el capítulo
cita con {=cap23.clave}.

Constantes y fuentes:
- c = 299 792 458 m/s (exacta, definición del metro).
- μ = GM = 3,986005·10¹⁴ m³/s² y Ω_E = 7,2921151467·10⁻⁵ rad/s, los
  valores que fija IS-GPS-200 (apartado 20.3.3.4.3) para el receptor.
- F = −2·√μ/c² = −4,442807633·10⁻¹⁰ s/√m (IS-GPS-200, 20.3.3.3.3.1),
  término relativista de excentricidad Δtᵣ = F·e·√A·sin E.
- Frecuencia nominal del reloj de los satélites 10,23 MHz; IS-GPS-200
  (3.3.1.1) dice que se fabrica desplazada a 10,22999999543 MHz.
- Radio ecuatorial WGS-84: 6 378 137 m. Día sidéreo: 86 164,0905 s;
  el periodo orbital GPS es medio día sidéreo.
Hipótesis del cálculo relativista: órbita circular, Tierra esférica
sin rotación para el potencial (se desprecian J2 y la velocidad del
receptor en la superficie, que cambian el resultado en menos de un
1 %).
"""
import json
import math

import numpy as np

C = 299_792_458.0
MU = 3.986005e14
OMEGA_E = 7.2921151467e-5
F_REL = -2 * math.sqrt(MU) / C**2
R_E = 6_378_137.0
DIA_SID = 86_164.0905
DIA = 86_400.0
F0 = 10.23e6
R_MEDIO = 6_371_000.0          # radio medio para haversine (esfera)


def coma(x, dec=1):
    s = f"{x:,.{dec}f}".replace(",", " ").replace(".", ",")
    # separador de miles: espacio fino solo para enteros de 5 o más cifras
    entero = s.split(",")[0].replace(" ", "")
    if len(entero.lstrip("-")) <= 4:
        s = s.replace(" ", "")
    return s


SUP = str.maketrans("-0123456789", "⁻⁰¹²³⁴⁵⁶⁷⁸⁹")


def sci(x, dec=1):
    """1,1·10⁻⁹ en lugar de 1.1e-09."""
    m, e = f"{x:.{dec}e}".split("e")
    return f"{m.replace('.', ',')}·10{str(int(e)).translate(SUP)}"


out = {}

# --- Órbita ---------------------------------------------------------
T = DIA_SID / 2
a = (MU * T**2 / (4 * math.pi**2)) ** (1 / 3)
v = math.sqrt(MU / a)
out["periodo_h"] = f"≈ {coma(T / 3600, 2)} h"
out["a_km"] = f"≈ {coma(a / 1e3, 0)} km"
out["altura_km"] = f"≈ {coma((a - R_E) / 1e3, 0)} km"
out["v_kms"] = f"≈ {coma(v / 1e3, 2)} km/s"
out["t_viaje_ms"] = f"≈ {coma((a - R_E) / C * 1e3, 0)} ms"
out["us_a_m"] = f"≈ {coma(C * 1e-6, 0)} m"
out["ns_a_m"] = f"≈ {coma(C * 1e-9, 2)} m"

# --- Señal L1 C/A (IS-GPS-200: 1575,42 MHz; código C/A de 1,023
# Mchip/s y 1023 chips; mensaje de navegación a 50 bit/s, tramas de
# 1500 bits y 25 páginas). Potencia de prueba del NEO-M8: −130 dBm.
F_L1, CHIP = 1575.42e6, 1.023e6
lam = C / F_L1
out["l1_lambda_cm"] = f"≈ {coma(lam * 100, 1)} cm"
out["chip_m"] = f"≈ {coma(C / CHIP, 0)} m"
out["chip_us"] = f"≈ {coma(1 / CHIP * 1e6, 3)} µs"
out["trama_s"] = f"{1500 // 50} s"
out["mensaje_min"] = f"{coma(25 * 1500 / 50 / 60, 1)} min"
ruido = -174 + 10 * math.log10(2 * CHIP)
out["ruido_dbm"] = f"≈ {coma(ruido, 0)} dBm"
out["snr_db"] = f"≈ {coma(-130 - ruido, 0)} dB"
out["ganancia_db"] = f"≈ {coma(10 * math.log10(CHIP / 1e3), 0)} dB"
# Doppler máximo visto por un receptor quieto en el ecuador, con el
# satélite en el plano del ecuador (caso geométrico más desfavorable)
vmax = 0.0
for k in range(3600):
    th = 2 * math.pi * k / 3600
    w = 2 * math.pi / T
    sx, sy = a * math.cos(th), a * math.sin(th)
    vx, vy = -a * w * math.sin(th), a * w * math.cos(th)
    dx, dy = sx - R_E, sy
    if dx * 1 < 0 and math.hypot(dx, dy) > 0:      # solo sobre el horizonte
        continue
    vr = (dx * vx + dy * vy) / math.hypot(dx, dy)
    vmax = max(vmax, abs(vr))
out["vr_max"] = f"≈ {coma(vmax, 0)} m/s"
out["doppler_max_khz"] = f"≈ {coma(vmax / lam / 1e3, 1)} kHz"
out["doppler_1ms_hz"] = f"≈ {coma(1 / lam, 1)} Hz"

# --- Relatividad ----------------------------------------------------
esp = -v**2 / (2 * C**2)                       # especial: atrasa
gen = MU / C**2 * (1 / R_E - 1 / a)            # general: adelanta
neto = esp + gen
out["rel_esp"] = f"≈ {coma(esp * 1e10, 2)}·10⁻¹⁰"
out["rel_gen"] = f"≈ +{coma(gen * 1e10, 2)}·10⁻¹⁰"
out["rel_neto"] = f"≈ +{coma(neto * 1e10, 2)}·10⁻¹⁰"
out["rel_esp_dia"] = f"≈ {coma(esp * DIA * 1e6, 1)} µs/día"
out["rel_gen_dia"] = f"≈ +{coma(gen * DIA * 1e6, 1)} µs/día"
out["rel_neto_dia"] = f"≈ +{coma(neto * DIA * 1e6, 1)} µs/día"
out["rel_km_dia"] = f"≈ {coma(neto * DIA * C / 1e3, 1)} km"
out["rel_m_min"] = f"≈ {coma(neto * 60 * C, 1)} m"
f_fab = F0 * (1 - neto)
out["f_fabrica"] = f"≈ {f_fab / 1e6:.11f} MHz".replace(".", ",")
out["f_fabrica_isgps"] = "10,2299999954326 MHz"
REL_ISGPS = 4.4647e-10                 # IS-GPS-200, 3.3.1.1: Δf/f
out["rel_isgps"] = "4,4647·10⁻¹⁰"
out["rel_dif_pct"] = f"≈ {coma(abs(neto - REL_ISGPS) / REL_ISGPS * 100, 1)} %"
out["rel_calc3"] = f"≈ {coma(neto * 1e10, 3)}·10⁻¹⁰"
out["F_rel"] = sci(F_REL, 9).replace("-", "−")
for e in (0.01, 0.02):
    amp = abs(F_REL) * e * math.sqrt(a)
    k = str(int(e * 100))
    out[f"exc_ns_{k}"] = f"≈ {coma(amp * 1e9, 1)} ns"
    out[f"exc_m_{k}"] = f"≈ {coma(amp * C, 1)} m"


# --- Trilateración con cuatro incógnitas ------------------------------
def ecef(lat, lon, h, r=R_E):
    la, lo = math.radians(lat), math.radians(lon)
    rr = r + h
    return np.array([rr * math.cos(la) * math.cos(lo),
                     rr * math.cos(la) * math.sin(lo),
                     rr * math.sin(la)])


def enu_base(lat, lon):
    la, lo = math.radians(lat), math.radians(lon)
    e = np.array([-math.sin(lo), math.cos(lo), 0])
    n = np.array([-math.sin(la) * math.cos(lo),
                  -math.sin(la) * math.sin(lo), math.cos(la)])
    u = np.array([math.cos(la) * math.cos(lo),
                  math.cos(la) * math.sin(lo), math.sin(la)])
    return e, n, u


def satelite(rx, lat, lon, az, el):
    """Satélite en la esfera de radio a visto con acimut y elevación."""
    e, n, u = enu_base(lat, lon)
    az, el = math.radians(az), math.radians(el)
    d = (math.cos(el) * math.sin(az) * e + math.cos(el) * math.cos(az) * n
         + math.sin(el) * u)
    # |rx + t·d| = a  →  t² + 2(rx·d)t + |rx|² − a² = 0
    b = rx @ d
    t = -b + math.sqrt(b * b - (rx @ rx - a * a))
    return rx + t * d


LAT, LON = 41.3870, 2.1700           # Barcelona (ejemplo)
RX = ecef(LAT, LON, 0.0)
SESGO = 1e-3                         # reloj del receptor adelantado 1 ms
GEOM_BUENA = [(0, 70), (90, 25), (200, 30), (300, 20), (45, 15)]
GEOM_MALA = [(80, 40), (95, 45), (110, 38), (100, 60)]


def resolver(sats, rho, it_max=10):
    x = np.zeros(4)                  # centro de la Tierra, sesgo 0
    hist = []
    for k in range(it_max):
        r = np.linalg.norm(sats - x[:3], axis=1)
        pred = r + x[3]
        G = np.hstack([-(sats - x[:3]) / r[:, None], np.ones((len(r), 1))])
        dx, *_ = np.linalg.lstsq(G, rho - pred, rcond=None)
        x = x + dx
        hist.append(np.linalg.norm(dx[:3]))
        if np.linalg.norm(dx) < 1e-4:
            break
    return x, k + 1, hist, G


def dop(G, lat, lon):
    e, n, u = enu_base(lat, lon)
    R = np.zeros((4, 4))
    R[:3, :3] = np.vstack([e, n, u]).T
    R[3, 3] = 1
    Q = np.linalg.inv((G @ R).T @ (G @ R))
    return (math.sqrt(np.trace(Q)), math.sqrt(Q[0, 0] + Q[1, 1] + Q[2, 2]),
            math.sqrt(Q[0, 0] + Q[1, 1]), math.sqrt(Q[2, 2]),
            math.sqrt(Q[3, 3]))


for nombre, geo in (("buena", GEOM_BUENA), ("mala", GEOM_MALA)):
    sats = np.array([satelite(RX, LAT, LON, az, el) for az, el in geo])
    rho = np.linalg.norm(sats - RX, axis=1) + C * SESGO
    x, nit, hist, G = resolver(sats, rho)
    g, p, h, vv, t = dop(G, LAT, LON)
    out[f"tri_{nombre}_nsat"] = str(len(geo))
    out[f"tri_{nombre}_it"] = str(nit)
    out[f"tri_{nombre}_err"] = sci(np.linalg.norm(x[:3] - RX)) + " m"
    out[f"tri_{nombre}_sesgo"] = f"≈ {coma(x[3] / C * 1e3, 6)} ms"
    out[f"gdop_{nombre}"] = f"≈ {coma(g, 1)}"
    out[f"pdop_{nombre}"] = f"≈ {coma(p, 1)}"
    out[f"hdop_{nombre}"] = f"≈ {coma(h, 1)}"
    out[f"vdop_{nombre}"] = f"≈ {coma(vv, 1)}"
    out[f"tdop_{nombre}"] = f"≈ {coma(t, 1)}"
    if nombre == "buena":
        out["tri_rho_min_km"] = f"≈ {coma(min(rho - C * SESGO) / 1e3, 0)} km"
        out["tri_rho_max_km"] = f"≈ {coma(max(rho - C * SESGO) / 1e3, 0)} km"
        out["tri_paso1_km"] = f"≈ {coma(hist[0] / 1e3, 0)} km"
        HDOP_BUENA = h
    else:
        HDOP_MALA = h
out["sesgo_km"] = f"≈ {coma(C * SESGO / 1e3, 0)} km"
UERE = 5.0                                  # hipótesis del ejemplo, m
out["err_h_buena"] = f"≈ {coma(UERE * HDOP_BUENA, 1)} m"
out["err_h_mala"] = f"≈ {coma(UERE * HDOP_MALA, 1)} m"


# Ejercicio 8: datos redondeados del enunciado
c8, mu8, R8, a8 = 2.998e8, 3.986005e14, 6.378e6, 2.656e7
e8 = mu8 / a8 / (2 * c8**2) * DIA * 1e6
g8 = mu8 / c8**2 * (1 / R8 - 1 / a8) * DIA * 1e6
out["e8_esp"] = f"≈ {coma(e8, 1)} µs/día"
out["e8_gen"] = f"≈ {coma(g8, 1)} µs/día"
out["e8_neto"] = f"≈ {coma(g8 - e8, 1)} µs/día"
out["e8_km"] = f"≈ {coma((g8 - e8) * 1e-6 * c8 / 1e3, 1)} km"

# --- NMEA ---------------------------------------------------------
def nmea_cs(frase):
    cuerpo = frase[1:frase.index("*")] if "*" in frase else frase[1:]
    x = 0
    for ch in cuerpo:
        x ^= ord(ch)
    return x


GGA = "$GPGGA,123519,4807.038,N,01131.000,E,1,08,0.9,545.4,M,46.9,M,,*47"
RMC = ("$GPRMC,123519,A,4807.038,N,01131.000,E,022.4,084.4,230394,"
       "003.1,W*6A")
VTG = "$GPVTG,054.7,T,034.4,M,005.5,N,010.2,K*48"
GSV = ("$GPGSV,2,1,08,01,40,083,46,02,17,308,41,12,07,344,39,14,22,"
       "228,45*75")
for k, f in (("gga", GGA), ("rmc", RMC), ("vtg", VTG), ("gsv", GSV)):
    out[f"cs_{k}"] = f"0x{nmea_cs(f):02X}"
    out[f"len_{k}"] = str(len(f) + 2)          # + CR LF
# Ejemplo de checksum a mano: frase corta
out["cs_corta"] = f"0x{nmea_cs('$GPTXT,AB*'):02X}"
# Lat 4807.038 N = 48° 7,038'
out["gga_lat"] = f"≈ {coma(48 + 7.038 / 60, 5)}°"
out["gga_lon"] = f"≈ {coma(11 + 31.000 / 60, 5)}°"
out["rmc_kmh"] = f"≈ {coma(22.4 * 1.852, 1)} km/h"
out["vtg_kmh"] = f"≈ {coma(5.5 * 1.852, 1)} km/h"
out["n_ms"] = f"{coma(1852 / 3600, 4)} m/s"
# Ocupación de la UART: juego típico por segundo (cifras de ejemplo)
BITS_CAR = 10                                   # 8N1
juego = [len(GGA), len(RMC), len(VTG), len(GSV), len(GSV), len(GSV),
         66, 50]                                # + GSA y GLL estimadas
car_s = sum(n + 2 for n in juego)
out["juego_car"] = str(car_s)
for baud in (9600, 38400, 115200):
    for hz in (1, 5, 10):
        occ = car_s * BITS_CAR * hz / baud * 100
        out[f"occ_{baud}_{hz}"] = f"≈ {coma(occ, 0)} %"
out["t_gga_9600"] = f"≈ {coma((len(GGA) + 2) * 10 / 9600 * 1e3, 1)} ms"
# Resolución de la posición NMEA
grado_lat = math.pi * R_MEDIO / 180
out["grado_lat_km"] = f"≈ {coma(grado_lat / 1e3, 2)} km"
out["minuto_lat_m"] = f"≈ {coma(grado_lat / 60, 0)} m"
out["res_4dec_m"] = f"≈ {coma(grado_lat / 60 * 1e-4 * 100, 1)} cm"
out["res_3dec_m"] = f"≈ {coma(grado_lat / 60 * 1e-3, 2)} m"
out["res_lon41_cm"] = (
    f"≈ {coma(grado_lat / 60 * 1e-4 * math.cos(math.radians(41)) * 100, 1)} cm")


# --- UBX ------------------------------------------------------------
def ubx(cls, id_, carga):
    cuerpo = bytes([cls, id_, len(carga) & 0xFF, len(carga) >> 8]) + carga
    ck_a = ck_b = 0
    for b in cuerpo:
        ck_a = (ck_a + b) & 0xFF
        ck_b = (ck_b + ck_a) & 0xFF
    return b"\xb5\x62" + cuerpo + bytes([ck_a, ck_b])


def hexs(b):
    return " ".join(f"{x:02X}" for x in b)


for hz in (1, 5, 10):
    ms = 1000 // hz
    f = ubx(0x06, 0x08, ms.to_bytes(2, "little") + b"\x01\x00\x01\x00")
    out[f"ubx_rate_{hz}"] = hexs(f)
    out[f"ubx_rate_{hz}_ck"] = hexs(f[-2:])
out["ubx_rate_len"] = str(len(ubx(0x06, 0x08, bytes(6))))


# --- Geodesia: haversine, rumbo y aproximación plana ----------------
def haversine(la1, lo1, la2, lo2, r=R_MEDIO):
    p1, p2 = math.radians(la1), math.radians(la2)
    dp, dl = p2 - p1, math.radians(lo2 - lo1)
    h = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.asin(math.sqrt(h))


def rumbo(la1, lo1, la2, lo2):
    p1, p2 = math.radians(la1), math.radians(la2)
    dl = math.radians(lo2 - lo1)
    y = math.sin(dl) * math.cos(p2)
    x = math.cos(p1) * math.sin(p2) - math.sin(p1) * math.cos(p2) * math.cos(dl)
    return (math.degrees(math.atan2(y, x)) + 360) % 360


def plana(la1, lo1, la2, lo2, r=R_MEDIO):
    x = math.radians(lo2 - lo1) * math.cos(math.radians((la1 + la2) / 2))
    y = math.radians(la2 - la1)
    return r * math.hypot(x, y)


MAD = (40.4169, -3.7035)    # Puerta del Sol (aprox.)
BCN = (41.3870, 2.1700)     # Plaça de Catalunya (aprox.)
d = haversine(*MAD, *BCN)
out["mad_bcn_km"] = f"≈ {coma(d / 1e3, 1)} km"
out["mad_bcn_rumbo"] = f"≈ {coma(rumbo(*MAD, *BCN), 1)}°"
out["mad_bcn_plana_km"] = f"≈ {coma(plana(*MAD, *BCN) / 1e3, 1)} km"
out["ecuador_90_km"] = f"≈ {coma(haversine(0, 0, 0, 90) / 1e3, 1)} km"
for dist in (100, 1000, 10000, 100000):
    # punto a «dist» metros al noreste de Barcelona
    dl = dist / R_MEDIO * math.cos(math.radians(45))
    la2 = BCN[0] + math.degrees(dl)
    lo2 = BCN[1] + math.degrees(dl / math.cos(math.radians(BCN[0])))
    h_ = haversine(*BCN, la2, lo2)
    p_ = plana(*BCN, la2, lo2)
    out[f"plana_err_{dist}"] = sci(abs(p_ - h_) / h_ * 100) + " %"
# Ejercicio: dos puntos de un campus (ejemplo)
P1, P2 = (41.38900, 2.11300), (41.38950, 2.11400)
out["e_campus_m"] = f"≈ {coma(haversine(*P1, *P2), 1)} m"
out["e_campus_rumbo"] = f"≈ {coma(rumbo(*P1, *P2), 1)}°"
out["e_campus_plana"] = f"≈ {coma(plana(*P1, *P2), 1)} m"
out["e_dy_m"] = f"≈ {coma(math.radians(0.0005) * R_MEDIO, 1)} m"
out["e_dx_m"] = f"≈ {coma(math.radians(0.001) * R_MEDIO * math.cos(math.radians(41.38925)), 1)} m"
# Geovalla: radio 50 m, histéresis 5 m (salida a 55 m)
out["geo_cep"] = "2,5 m"

# Coordenadas en float (24 bits de mantisa): paso a 41°
ulp = 2.0 ** (math.floor(math.log2(41.387)) - 23)
out["float_ulp_grados"] = sci(ulp)
out["float_ulp_m"] = f"≈ {coma(math.radians(ulp) * R_MEDIO, 1)} m"
# GPX: un punto cada 5 s, unos 110 bytes por punto (línea de 23c)
out["gpx_kb_h"] = f"≈ {coma(3600 / 5 * 110 / 1000, 0)} kB"
out["gpx_bytes_pt"] = "110"
# GGA + RMC a 5 Hz y 115 200 baudios
car = len(GGA) + 2 + len(RMC) + 2
out["ggarmc_car"] = str(car)
out["occ_ggarmc_5"] = f"≈ {coma(car * 10 * 5 / 115200 * 100, 0)} %"
out["t_car_9600_ms"] = f"≈ {coma(10 / 9600 * 1e3, 2)} ms"
# Figura de precisión: radio del 95 % con CEP50 = 2,5 m (Rayleigh)
sig = 2.5 / math.sqrt(2 * math.log(2))
out["cep95_m"] = f"≈ {coma(sig * math.sqrt(-2 * math.log(0.05)), 1)} m"

# --- PPS y reloj del ESP32 ------------------------------------------
for ppm in (10, 20):
    out[f"deriva_{ppm}_h"] = f"≈ {coma(ppm * 1e-6 * 3600 * 1e3, 0)} ms"
    out[f"deriva_{ppm}_dia"] = f"≈ {coma(ppm * 1e-6 * DIA, 2)} s"
out["ppm_ejemplo"] = f"≈ {coma((1_000_012 - 1_000_000) / 1e6 * 1e6, 0)} ppm"

# --- Ahorro de energía (hipótesis del ejercicio) --------------------
CAP = 2000.0               # mAh
for nombre, i in (("cont", 30.0), ("ahorro", 12.0)):
    out[f"aut_{nombre}_h"] = f"≈ {coma(CAP / i, 0)} h"
out["aut_ciclo_ma"] = f"≈ {coma((30.0 * 1 + 0.05 * 59) / 60, 2)} mA"
out["aut_ciclo_h"] = f"≈ {coma(CAP / ((30.0 * 1 + 0.05 * 59) / 60), 0)} h"

# --- INA219 -------------------------------------------------------
RSH = 0.1
for mv in (40, 80, 160, 320):
    out[f"ina_imax_{mv}"] = f"≈ {coma(mv / 1e3 / RSH, 1)} A"
out["ina_lsb_i"] = f"{coma(10e-6 / RSH * 1e3, 1)} mA"
out["ina_p_2a"] = f"{coma(2.0**2 * RSH, 1)} W"
out["ina_caida_2a"] = f"{coma(2.0 * RSH * 1e3, 0)} mV"
out["ina_reg_ej"] = f"{coma(0x0FA0 * 10e-6 * 1e3, 1)} mV"
out["ina_reg_ej_i"] = f"{coma(0x0FA0 * 10e-6 / RSH * 1e3, 0)} mA"
out["ina_bus_ej"] = f"{coma((0x2EE2 >> 3) * 4e-3, 3)} V"
out["ina_e_r"] = f"{coma(0.01, 2)} Ω"
out["ina_e_imax"] = f"≈ {coma(0.32 / 0.01, 0)} A"
out["ina_e_lsb"] = f"{coma(10e-6 / 0.01 * 1e3, 0)} mA"
out["ina_e_p"] = f"{coma(10**2 * 0.01, 0)} W"

# --- INMP441 ------------------------------------------------------
pico = (2**23 - 1) * 10 ** (-26 / 20)
out["inmp_pico"] = coma(pico, 0)
out["inmp_offset"] = "120 dB"
rms_ej = 0.01                                   # 0,01 FS RMS
dbfs = 20 * math.log10(rms_ej * math.sqrt(2))   # dBFS referidos a seno
out["inmp_ej_dbfs"] = f"≈ {coma(dbfs, 1)} dBFS"
out["inmp_ej_spl"] = f"≈ {coma(dbfs + 120, 1)} dB SPL"
out["inmp_bclk_16k"] = f"{coma(16000 * 64 / 1e6, 3)} MHz"

# --- MAX30102 -----------------------------------------------------
out["max_bpm_08"] = f"{coma(60 / 0.8, 0)} pulsaciones/min"
out["ema_tau_muestras"] = f"≈ {coma(1 / 0.05, 0)}"
# 23i: setup(0x1F, 4, 2, 100, …) toma 100 muestras/s y promedia 4 en
# el chip (SMP_AVE, hoja de datos 19-7740): la FIFO entrega 100/4
MAX_FS, MAX_MEDIA = 100, 4
out["max_fifo_sps"] = f"{coma(MAX_FS / MAX_MEDIA, 0)} muestras/s"
out["ema_tau_s"] = f"≈ {coma(1 / 0.05 / (MAX_FS / MAX_MEDIA), 1)} s"
out["max_bpm_ej"] = f"≈ {coma(60 / (36 / 50), 1)} pulsaciones/min"

# --- RC522 --------------------------------------------------------
out["rfid_lambda"] = f"≈ {coma(C / 13.56e6, 1)} m"
out["rfid_bit_us"] = f"≈ {coma(128 / 13.56e6 * 1e6, 2)} µs"

# --- Ejercicios ---------------------------------------------------
out["e1_lat"] = f"≈ {coma(41 + 24.0832 / 60, 6)}°"
out["e1_lon"] = f"≈ {coma(2 + 10.1520 / 60, 6)}°"
out["e2_ac"] = f"0x{nmea_cs('$GPTXT,AC*'):02X}"
out["e3_kmh"] = f"≈ {coma(12.6 * 1.852, 1)} km/h"
out["e3_ms"] = f"≈ {coma(12.6 * 1852 / 3600, 2)} m/s"
out["e4_km"] = f"≈ {coma(0.070 * C / 1e3, 0)} km"
out["e7_09"] = f"≈ {coma(4 * 0.9, 1)} m"
out["e7_6"] = f"{coma(4 * 6, 0)} m"
f4 = ubx(0x06, 0x08, (250).to_bytes(2, "little") + b"\x01\x00\x01\x00")
out["e10_trama"] = hexs(f4)
ack = bytes([0x05, 0x01, 0x02, 0x00, 0x06, 0x08])
ca = cb = 0
pasos = []
for b in ack:
    ca = (ca + b) & 0xFF
    cb = (cb + ca) & 0xFF
    pasos.append(f"{ca:02X}/{cb:02X}")
out["e9_ck"] = f"{ca:02X} {cb:02X}"
out["e9_pasos"] = ", ".join(pasos)
f4p = []
ca = cb = 0
for b in f4[2:-2]:
    ca = (ca + b) & 0xFF
    cb = (cb + ca) & 0xFF
    f4p.append(f"{ca:02X}/{cb:02X}")
out["e10_pasos"] = ", ".join(f4p)

out = {k: v.replace("≈ -", "≈ −") for k, v in out.items()}
print(json.dumps(out, ensure_ascii=False, indent=1))
