"""Capítulo 54 (Modbus RTU sobre RS-485): tiempos de carácter y
silencios, CRC paso a paso, polarización y terminación del bus, carga
del bus y duración de una transacción.

Imprime un único JSON {clave: texto ya formateado} para el maquetador.
Datos y fuentes:
  - MODBUS over Serial Line V1.02: carácter RTU de 11 bits (inicio, 8
    datos, paridad y parada, o 2 paradas sin paridad); t1,5 y t3,5; por
    encima de 19 200 baudios, 750 µs y 1,750 ms fijos (2.5.1.1);
    polarización con 450-650 Ω a 5 V (3.4.6); terminación de 150 Ω o
    120 Ω + 1 nF (3.4.5); 32 equipos sin repetidor (3.4.1); 1000 m a
    9600 baudios (3.4.3); ADU máxima de 256 B (2.5.1.1).
  - CRC-16/MODBUS: polinomio reflejado 0xA001, inicial 0xFFFF (6.2.2).
  - MAX3483-MAX3491 de Analog Devices: umbral del receptor ±200 mV,
    resistencia de entrada de 12 kΩ como mínimo (1 carga unitaria).
  - eModbus 1.7.4, RTUutils.cpp: intervalo = 35 000 000 / baudios µs
    (10 bits por carácter), con un mínimo de 1750 µs.
Hipótesis (se dicen en el texto): el esclavo tarda 10 ms en contestar;
factor de velocidad del par trenzado 0,66.
"""
import json


def num(x, dec=1):
    s = f"{x:,.{dec}f}"
    return s.replace(",", " ").replace(".", ",").replace(" ", ".")


def tiempos(b, bits=11):
    tc = bits / b
    if b > 19200:
        return tc, 750e-6, 1750e-6
    return tc, 1.5 * tc, 3.5 * tc


r = {}
for b in (1200, 2400, 4800, 9600, 19200, 38400, 57600, 115200):
    tc, t15, t35 = tiempos(b)
    r[f"tc_{b}"] = f"{num(tc * 1e3, 3)} ms"
    r[f"t15_{b}"] = f"{num(t15 * 1e3, 3)} ms"
    r[f"t35_{b}"] = f"{num(t35 * 1e3, 3)} ms"
    # silencios que la norma daría sin el valor fijo
    r[f"t35n_{b}"] = f"{num(3.5 * 11 / b * 1e3, 3)} ms"

# eModbus: 10 bits por carácter
for b in (9600, 19200, 115200):
    em = max(35_000_000 // b, 1750)
    r[f"emodbus_{b}"] = f"{num(em / 1e3, 3)} ms"
r["emodbus_dif_9600"] = f"≈ {num((3.5 * 11 / 9600 - 35e6 // 9600 / 1e6) * 1e6, 0)} µs"

# ADU máxima y caudal útil de la línea
r["adu_max_9600"] = f"≈ {num(256 * 11 / 9600 * 1e3, 0)} ms"
r["bits_util"] = f"≈ {num(8 / 11 * 100, 1)} %"


# CRC paso a paso del primer byte de 11 03 00 6B 00 03
def crc_pasos(datos):
    crc, pasos = 0xFFFF, []
    for byte in datos:
        crc ^= byte
        pasos.append(("xor", byte, crc))
        for _ in range(8):
            lsb = crc & 1
            crc >>= 1
            if lsb:
                crc ^= 0xA001
            pasos.append(("desp", lsb, crc))
    return crc, pasos


trama = bytes.fromhex("1103006B0003")
crc, pasos = crc_pasos(trama)
for k, (tipo, x, c) in enumerate(pasos[:9]):
    r[f"crc_p{k}"] = f"0x{c:04X}"
    r[f"crc_b{k}"] = f"{x}"
r["crc_ej"] = f"0x{crc:04X}"
r["crc_ej_bajo"] = f"{crc & 0xFF:02X}"
r["crc_ej_alto"] = f"{crc >> 8:02X}"
r["crc_ej_trama"] = (trama + bytes((crc & 0xFF, crc >> 8))).hex(" ").upper()

# ------------------------------------------------------ polarización
UMBRAL = 0.200
RT = 120 / 2                     # dos terminaciones de 120 Ω en paralelo


def v_reposo(vcc, rpol, rcarga):
    """Tensión A-B en reposo: divisor Rpu - (Rcarga) - Rpd."""
    return vcc * rcarga / (2 * rpol + rcarga)


def paralelo(*rs):
    return 1 / sum(1 / x for x in rs)


r["rt"] = f"{num(RT, 0)} Ω"
for vcc in (5.0, 3.3):
    for rpol in (560, 680):
        v = v_reposo(vcc, rpol, RT)
        r[f"vab_{str(vcc).replace('.', '')}_{rpol}"] = f"≈ {num(v * 1e3, 0)} mV"
# 32 cargas unitarias de 12 kΩ: carga diferencial ≈ 24 kΩ / 32
RUL = paralelo(*([24e3] * 32))
r["r_32ul"] = f"≈ {num(RUL, 0)} Ω"
r["rt_32ul"] = f"≈ {num(paralelo(RT, RUL), 1)} Ω"
r["vab_5_560_32"] = f"≈ {num(v_reposo(5, 560, paralelo(RT, RUL)) * 1e3, 0)} mV"
# resistencia máxima de polarización para 200 mV
for vcc in (5.0, 3.3):
    rmax = (vcc * RT / UMBRAL - RT) / 2
    r[f"rpol_max_{str(vcc).replace('.', '')}"] = f"≈ {num(rmax, 0)} Ω"
    rmax32 = (vcc * paralelo(RT, RUL) / UMBRAL - paralelo(RT, RUL)) / 2
    r[f"rpol_max32_{str(vcc).replace('.', '')}"] = f"≈ {num(rmax32, 0)} Ω"
# montaje del libro: transceptor de 3,3 V con 390 Ω (serie E12)
r["vab_33_390"] = f"≈ {num(v_reposo(3.3, 390, RT) * 1e3, 0)} mV"
r["vab_33_390_32"] = f"≈ {num(v_reposo(3.3, 390, paralelo(RT, RUL)) * 1e3, 0)} mV"
r["i_pol_33_390"] = f"≈ {num(3.3 / (2 * 390 + RT) * 1e3, 1)} mA"
r["i_pol_5_560"] = f"≈ {num(5 / (2 * 560 + RT) * 1e3, 1)} mA"
r["p_pol_5_560"] = f"≈ {num(5 / (2 * 560 + RT) * 1e3 * 5, 0)} mW"
# con terminación de 120 Ω + 1 nF (CA): en reposo la terminación no
# carga en continua; solo las 32 cargas unitarias
r["vab_ca_5_560"] = f"≈ {num(v_reposo(5, 560, RUL), 2)} V"
r["tau_ca"] = f"{num(120 * 1e-9 * 1e9, 0)} ns"
# carga que ve el emisor: terminaciones, polarización y receptores
carga = paralelo(RT, 2 * 560, RUL)
r["carga_driver"] = f"≈ {num(carga, 1)} Ω"

# ------------------------------------------------- longitud y nodos
v = 0.66 * 3e8
r["t_1000m"] = f"≈ {num(1000 / v * 1e6, 1)} µs"
r["bit_9600"] = f"≈ {num(1 / 9600 * 1e6, 0)} µs"
r["nodos_1_8"] = f"{32 * 8}"
r["nodos_pol"] = f"{32 - 4}"

# ------------------------------------- una transacción (función 03/04)
RESP_MS = 10e-3


def transaccion(b, nreg, t_resp=RESP_MS):
    tc, _, t35 = tiempos(b)
    pet, resp = 8, 5 + 2 * nreg
    return (pet + resp) * tc + t35 + t_resp + t35


for b in (2400, 9600, 19200, 115200):
    r[f"tr2_{b}"] = f"≈ {num(transaccion(b, 2) * 1e3, 1)} ms"
# SDM120: 5 lecturas sueltas frente a una de 0x0000 a 0x0049 (74 reg.)
sueltas = 5 * transaccion(2400, 2)
una = transaccion(2400, 74)
r["sdm_5_sueltas"] = f"≈ {num(sueltas * 1e3, 0)} ms"
r["sdm_una"] = f"≈ {num(una * 1e3, 0)} ms"
r["sdm_5_sueltas_9600"] = f"≈ {num(5 * transaccion(9600, 2) * 1e3, 0)} ms"
# ModbusMaster: plazo fijo de 2000 ms si el esclavo no contesta
r["mm_plazo"] = "2000 ms"
# ------------------------------------------------------- ejercicios
crc0207, pasos0207 = crc_pasos(bytes.fromhex("0207"))
r["e6_crc"] = f"0x{crc0207:04X}"
r["e6_tras_02"] = f"0x{pasos0207[8][2]:04X}"
r["e6_xor_07"] = f"0x{pasos0207[9][2]:04X}"
r["e7_5_620"] = f"≈ {num(v_reposo(5, 620, RT) * 1e3, 0)} mV"
r["e7_33_620"] = f"≈ {num(v_reposo(3.3, 620, RT) * 1e3, 0)} mV"
r["e8_ul"] = f"{20 + 12 / 4:g}"
r["e8_max"] = f"{32 - 4}"


def tr10(b, nreg, t_resp):
    tc = 10 / b
    t35 = 1750e-6 if b > 19200 else 3.5 * tc
    return (8 + 5 + 2 * nreg) * tc + 2 * t35 + t_resp


r["e9_2400"] = f"≈ {num(5 * tr10(2400, 2, 20e-3) * 1e3, 0)} ms"
r["e9_9600"] = f"≈ {num(5 * tr10(9600, 2, 20e-3) * 1e3, 0)} ms"
r["e9_una_2400"] = f"≈ {num(tr10(2400, 2, 20e-3) * 1e3, 1)} ms"
# 10: 6 SDM120 (5 lecturas) y 2 sensores (1) a 19 200 8E1
t1 = transaccion(19200, 2)
n_lect = 6 * 5 + 2
r["e10_tr"] = f"≈ {num(t1 * 1e3, 1)} ms"
r["e10_n"] = f"{n_lect}"
r["e10_ciclo"] = f"≈ {num(n_lect * t1 * 1e3, 0)} ms"
r["e10_mudo"] = f"≈ {num((n_lect * t1 + 0.2) * 1e3, 0)} ms"
agr = 6 * transaccion(19200, 74) + 2 * t1
r["e10_agrupado"] = f"≈ {num(agr * 1e3, 0)} ms"
r["e10_agrupado_mudo"] = f"≈ {num((agr + 0.2) * 1e3, 0)} ms"
# 13: hueco de 2 caracteres a 19 200
tc19, t15_19, _ = tiempos(19200)
r["e13_hueco"] = f"≈ {num(2 * tc19 * 1e3, 3)} ms"
r["e13_t15"] = f"{num(t15_19 * 1e3, 3)} ms"

print(json.dumps(r, ensure_ascii=False))
