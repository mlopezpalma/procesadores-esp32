"""Capítulo 55 (Modbus TCP y pasarelas): tamaño de la ADU TCP, coste
en el cable Ethernet, tiempo de sondeo de un bus RTU con N esclavos y
latencia de la pasarela.

Imprime un único JSON {clave: texto ya formateado} para el maquetador.
Datos y fuentes:
  - MODBUS Messaging on TCP/IP Implementation Guide V1.0b: cabecera
    MBAP de 7 B, puerto 502, ADU máxima de 260 B.
  - MODBUS over Serial Line V1.02: carácter de 11 bits, t3,5 (fijo en
    1,750 ms por encima de 19 200 baudios).
  - IEEE 802.3: cabecera 14 B, FCS 4 B, preámbulo y SFD 8 B, hueco 12 B,
    carga mínima 46 B; IPv4 y TCP sin opciones, 20 + 20 B.
Hipótesis (se dicen en el texto): el esclavo tarda 10 ms en contestar;
cada lectura pide 2 registros; el plazo de un esclavo mudo es de
300 ms (el de la pasarela 55c).
"""
import json


def num(x, dec=1):
    s = f"{x:,.{dec}f}"
    return s.replace(",", " ").replace(".", ",").replace(" ", ".")


r = {}
MBAP = 7
pet = MBAP + 5                              # lectura: fc, dir, cantidad
resp = MBAP + 2 + 4                         # fc, contador, 2 registros
r["adu_pet"] = f"{pet} B"
r["adu_resp"] = f"{resp} B"
r["adu_max"] = f"{253 + MBAP} B"
r["rtu_pet"] = "8 B"
r["rtu_resp"] = "9 B"


def en_cable(adu):
    carga = max(adu + 40, 46)
    return carga + 14 + 4 + 8 + 12


r["cable_pet"] = f"{en_cable(pet)} B"
r["cable_ef"] = f"≈ {num(4 / en_cable(resp) * 100, 1)} %"
r["cable_us"] = f"≈ {num((en_cable(pet) + en_cable(resp)) * 8 / 100e6 * 1e6, 1)} µs"

# ------------------------------------------------ sondeo de N esclavos
T_RESP, PLAZO = 10e-3, 0.300


def tiempos(b, bits=11):
    tc = bits / b
    return tc, (1750e-6 if b > 19200 else 3.5 * tc)


def transaccion(b, nreg=2):
    tc, t35 = tiempos(b)
    return (8 + 5 + 2 * nreg) * tc + 2 * t35 + T_RESP


for b in (9600, 19200, 115200):
    t = transaccion(b)
    r[f"tr_{b}"] = f"≈ {num(t * 1e3, 1)} ms"
    r[f"max_{b}"] = f"≈ {num(1 / t, 0)} peticiones/s"
    for n in (1, 8, 32):
        r[f"ciclo_{b}_{n}"] = f"≈ {num(n * t * 1e3, 0)} ms"
# ejemplo del texto: 8 esclavos a 19 200, uno mudo
t19 = transaccion(19200)
r["ciclo_mudo"] = f"≈ {num((7 * t19 + PLAZO) * 1e3, 0)} ms"
r["ciclo_mudo_mm"] = f"≈ {num((7 * t19 + 2.0) * 1e3, 0)} ms"
r["frac_mudo"] = f"≈ {num(PLAZO / (7 * t19 + PLAZO) * 100, 0)} %"
# lo que cuesta el tiempo de respuesta frente a los bytes a 115 200
tc, t35 = tiempos(115200)
r["frac_resp_115200"] = f"≈ {num(T_RESP / transaccion(115200) * 100, 0)} %"
# pasarela: lo que añade la red frente al bus
r["pasarela_bus"] = f"≈ {num(t19 * 1e3, 1)} ms"
# dos clientes que sondean a la vez 8 esclavos cada uno cada segundo
carga = 2 * 8 * t19
r["dos_clientes"] = f"≈ {num(carga * 100, 0)} %"
# ------------------------------------------------------- ejercicios


def crc16(datos):
    """CRC-16/MODBUS (MODBUS over Serial Line V1.02, 6.2.2)."""
    c = 0xFFFF
    for b in datos:
        c ^= b
        for _ in range(8):
            c = (c >> 1) ^ 0xA001 if c & 1 else c >> 1
    return c


def con_crc(h):
    d = bytes.fromhex(h)
    c = crc16(d)
    return (d + bytes((c & 0xFF, c >> 8))).hex(" ").upper()


r["e2_rtu"] = con_crc("0A0400020001")
r["e2_resp"] = con_crc("0A04020672")
r["e1_valor"] = f"{300:04X}"
r["e5_38400"] = f"≈ {num(transaccion(38400) * 1e3, 1)} ms"
r["e6_ciclo"] = f"≈ {num(12 * t19 * 1e3, 0)} ms"
e6 = 10 * t19 + 2 * PLAZO
r["e6_mudos"] = f"≈ {num(e6 * 1e3, 0)} ms"
r["e6_frac"] = f"≈ {num(2 * PLAZO / e6 * 100, 0)} %"
lect = 10 * 5
r["e10_lect"] = f"{lect}"
r["e10_t"] = f"≈ {num(lect * t19, 2)} s"
r["e10_ocup1"] = f"≈ {num(lect * t19 / 10 * 100, 0)} %"
r["e10_ocup3"] = f"≈ {num(3 * lect * t19 / 10 * 100, 0)} %"

print(json.dumps(r, ensure_ascii=False))
