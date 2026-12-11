"""Capítulo 10 — UART y RS-232/RS-485: todos los números calculados.

Imprime un único JSON {clave: texto ya formateado} que el maquetador
sustituye en el capítulo como {=cap10.clave}.

Fuentes de las hipótesis:
- Divisor del ESP32: uart_ll_set_baudrate() de ESP-IDF 5.5
  (hal/uart_ll.h): clk_div = floor(16·f_sclk / baudios), con 4 bits
  de fracción. Reloj por defecto (clk_tree_defs.h): APB 80 MHz en
  ESP32, S2, S3 y C3; PLL_F80M (80 MHz) en C6; PLL_F48M (48 MHz) en H2.
- FIFO de 128 bytes: SOC_UART_FIFO_LEN en soc_caps.h.
- ATmega328P: UBRR = round(f/(16·baud)) - 1 (U2X=0) o /8 (U2X=1).
"""
import json
import math


def num(x, dec=2):
    """Número con coma decimal."""
    return f"{x:.{dec}f}".replace(".", ",")


def miles(x):
    """Entero con espacio fino de miles."""
    return f"{int(round(x)):,}".replace(",", " ")


def tiempo(s):
    """Tiempo con la unidad más cómoda."""
    if s >= 1e-3:
        return f"{num(s * 1e3)} ms"
    return f"{num(s * 1e6)} µs"


R = {}
BAUDIOS = (9600, 115200, 921600)

# ---- tiempo de bit, de trama y caudal útil
for b in BAUDIOS:
    tb = 1 / b
    R[f"tbit_{b}"] = "≈ " + tiempo(tb)
    R[f"ttrama_{b}"] = "≈ " + tiempo(10 * tb)
    R[f"caudal8n1_{b}"] = f"{miles(b / 10)} B/s"
    R[f"caudal8e1_{b}"] = f"≈ {miles(b / 11)} B/s"
R["eficiencia8n1"] = "80 %"
R["eficiencia8e1"] = "≈ 72,7 %"

# ---- error de baudios admisible (trama 8N1, centro de la parada = 9,5 bits)
OS = 16
total = (0.5 - 1 / OS) / 9.5
ideal = 0.5 / 9.5
R["err_total16"] = f"≈ {num(total * 100, 1)} %"
R["err_extremo16"] = f"≈ ±{num(total * 50, 1)} %"
R["err_ideal"] = f"≈ {num(ideal * 100, 1)} %"
R["err_8e1"] = f"≈ {num((0.5 - 1 / OS) / 10.5 * 100, 1)} %"
R["deriva_bit"] = num(9.5 * 0.03, 3)
R["deriva_3pc"] = f"≈ {num(9.5 * 3, 1)} % de bit"
R["err_total8"] = f"≈ {num((0.5 - 1 / 8) / 9.5 * 100, 1)} %"
R["incert16"] = f"{num(100 / OS, 2)} % de bit"


# ---- divisor fraccionario del ESP32
def esp32_real(f, b):
    div = (16 * f) // b          # entero: parte entera·16 + fracción
    return div >> 4, div & 0xF, 16 * f / div


for f, nombre in ((80_000_000, "80"), (48_000_000, "48")):
    for b in (115200, 921600):
        ent, frac, real = esp32_real(f, b)
        err = (real - b) / b * 100
        R[f"div_{nombre}_{b}"] = f"{ent} + {frac}/16"
        r = miles(math.floor(real)) + num(real % 1, 1)[1:]
        R[f"real_{nombre}_{b}"] = f"≈ {r} baudios"
        R[f"err_{nombre}_{b}"] = f"{'+' if err >= 0 else '−'}" \
            f"{num(abs(err), 4)} %"


ent, frac, real = esp32_real(80_000_000, 250000)
R["div_80_250000"] = f"{ent} + {frac}/16"
R["err_80_250000"] = f"{num((real - 250000) / 250000 * 100, 4)} %"
ent, frac, real = esp32_real(80_000_000, 9600)
R["div_80_9600"] = f"{ent} + {frac}/16"


# ---- ATmega328P a 16 MHz (divisor entero)
def avr(b, u2x):
    k = 8 if u2x else 16
    ubrr = round(16e6 / (k * b)) - 1
    real = 16e6 / (k * (ubrr + 1))
    return ubrr, real, (real - b) / b * 100


for u in (0, 1):
    ubrr, real, err = avr(115200, u)
    R[f"avr_ubrr_u2x{u}"] = str(ubrr)
    R[f"avr_real_u2x{u}"] = f"≈ {miles(real)} baudios"
    R[f"avr_err_u2x{u}"] = f"{'+' if err >= 0 else '−'}{num(abs(err), 1)} %"


# ---- CRC-16/CCITT-FALSE (polinomio 0x1021, valor inicial 0xFFFF)
def crc16(datos):
    crc = 0xFFFF
    for byte in datos:
        crc ^= byte << 8
        for _ in range(8):
            crc = ((crc << 1) ^ 0x1021) if crc & 0x8000 else crc << 1
            crc &= 0xFFFF
    return crc


R["crc_123456789"] = f"0x{crc16(b'123456789'):04X}"
R["crc_hola"] = f"0x{crc16(b'Hola'):04X}"
R["crc_prob_no_detecta"] = f"≈ 1 entre {miles(2 ** 16)}"

# ---- FIFO de 128 bytes
for b in (115200, 921600):
    R[f"fifo_{b}"] = "≈ " + tiempo(128 * 10 / b)
    R[f"umbral120_{b}"] = "≈ " + tiempo(8 * 10 / b)   # margen de 8 bytes

R["fifo_resto_2ms"] = "≈ " + tiempo(2e-3 - 128 * 10 / 921600)
R["div16_921600"] = num(16 * 80e6 / 921600, 1)
R["muestras_1mhz"] = f"≈ {num(1e6 / 115200, 1)}"
R["muestras_4mhz"] = f"≈ {num(4e6 / 115200, 1)}"

# ---- RS-485
R["trama_rs485_8B"] = "≈ " + tiempo(8 * 10 / 115200)
R["giro_1car"] = "≈ " + tiempo(10 / 115200)
R["modbus_35car_9600"] = "≈ " + tiempo(3.5 * 11 / 9600)
v = 0.66 * 299_792_458
R["prop_1200m"] = "≈ " + tiempo(1200 / v)
R["prop_m"] = f"≈ {num(1e9 / v, 1)} ns/m"
# ciclo pregunta-respuesta: 8 B + 8 B a 115200, dos propagaciones
# de 1200 m y dos giros de un carácter
ciclo = 16 * 10 / 115200 + 2 * 1200 / v + 2 * 10 / 115200
R["ciclo_datos"] = "≈ " + tiempo(16 * 10 / 115200)
R["ciclo_prop"] = "≈ " + tiempo(2 * 1200 / v)
R["ciclo_giros"] = "≈ " + tiempo(2 * 10 / 115200)
R["pol_suma"] = f"{miles(3.3 * 60 / 0.2)} Ω"
R["ciclo_consulta"] = "≈ " + tiempo(ciclo)
R["consultas_s"] = f"≈ {miles(1 / ciclo)} consultas/s"
R["consultas_esclavo"] = f"≈ {miles(1 / ciclo / 10)} consultas/s"
R["rt_paralelo"] = "60 Ω"
i_term = 1.5 / 60
R["i_term"] = f"≈ {num(i_term * 1e3, 0)} mA"
# polarización: 3,3 V · 60 / (2R + 60) >= 0,2 V
r_pol = (3.3 * 60 / 0.2 - 60) / 2
R["r_polarizacion"] = f"≈ {miles(r_pol)} Ω"
R["r_polarizacion_5v"] = f"≈ {miles((5 * 60 / 0.2 - 60) / 2)} Ω"
R["v_pol_680"] = f"≈ {num(3.3 * 60 / (2 * 680 + 60) * 1e3, 0)} mV"
R["v_pol_390"] = f"≈ {num(3.3 * 60 / (2 * 390 + 60) * 1e3, 0)} mV"

print(json.dumps(R, ensure_ascii=False, indent=1))
