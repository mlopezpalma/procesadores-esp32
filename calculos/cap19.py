"""Capítulo 19 (comparativa de buses): la tabla del capítulo, los
alcances calculados y los caudales que piden los sensores típicos.

Imprime un único JSON {clave: texto ya formateado} para el maquetador.
La lista BUSES la usa también la figura 19_mapa_buses.py, para que la
tabla y el dibujo salgan de los mismos números.

Cada fila dice de dónde sale cada valor («base»):
  - UM10204 (NXP, I2C): 100/400/1000 kHz, Cb ≤ 400 pF (550 pF en
    Fm+), direcciones de 7 bits;
  - TIA-485-A: 32 cargas unidad; el capítulo de UART usa 1200 m;
  - ISO 11898-2 (CAN de alta velocidad): hasta 1 Mbit/s;
  - USB 2.0: 12 Mbit/s en full speed, 127 dispositivos por
    controlador (direcciones de 7 bits, la 0 para enumerar), cable de
    5 m como máximo;
  - IEEE 802.3 100BASE-TX: 100 Mbit/s, segmentos de 100 m;
  - SPI, I2S y SDMMC no tienen distancia normalizada: se usa la regla
    de longitud crítica del capítulo de SPI, que es una regla de diseño.
  - El número de capítulo de la columna «base» sale de esquema.md.
Hipótesis de los cálculos (se dicen en el texto):
  - I2C: cable de 60 pF/m, 4 módulos de 10 pF y el pin del ESP32;
  - CAN: punto de muestreo al 75 % del bit, 2 × 150 ns de retardo de
    los transceptores y 5 ns/m de propagación en el cable.
"""
import json
import re
import subprocess
import sys
from pathlib import Path


def num(x, dec=1):
    s = f"{x:,.{dec}f}"
    return s.replace(",", " ").replace(".", ",").replace(" ", ".")


def otro(cap: str) -> dict:
    """JSON de otro capítulo: los números no se copian a mano."""
    scr = Path(__file__).resolve().parent / f"{cap}.py"
    out = subprocess.run([sys.executable, "-I", str(scr)], text=True,
                         capture_output=True, check=True).stdout
    return json.loads(out)


def valor(texto: str) -> float:
    """'≈ 14,3 kbit/s' -> 14.3 (primer número del texto)."""
    m = re.search(r"[\d.]+(?:,\d+)?", texto)
    return float(m.group().replace(".", "").replace(",", "."))


ESQUEMA = Path(__file__).resolve().parents[2] / "esquema.md"


def cap(titulo: str) -> str:
    """Número del capítulo cuyo título en el esquema empieza por
    `titulo`. Nunca a mano: cambia si se renumera."""
    texto = ESQUEMA.read_text(encoding="utf-8")
    hits = re.findall(rf"^(\d+)\. \*\*{re.escape(titulo)}", texto,
                      re.M)
    if len(hits) != 1:
        raise SystemExit(f"esquema.md: «{titulo}» da {len(hits)}"
                         " capítulos")
    return hits[0]


c13, c14 = otro("cap13"), otro("cap14")
ow_bps = valor(c13["kbit"]) * 1e3
ow_m = valor(c13["l_max_10"])
i2s_bps = valor(c14["bclk_cd"]) * 1e6

# ---- alcances calculados con hipótesis
C_CABLE, C_MOD, N_MOD = 60e-12, 10e-12, 4
i2c_m = (400e-12 - (N_MOD + 1) * C_MOD) / C_CABLE
T_TRX, T_PROP = 150e-9, 5e-9
can = {}
for kbps in (1000, 500, 125):
    tb = 1 / (kbps * 1e3)
    can[kbps] = (0.75 * tb - 2 * T_TRX) / (2 * T_PROP)

# nombre, bit/s máximos típicos, metros, nodos, hilos, base
BUSES = [
    ("UART TTL", 921600, 1, "2", "TX, RX, GND",
     f"cap. {cap('UART y RS-232')} (alcance práctico)"),
    ("RS-485", 115200, 1200, "32 cargas unidad", "A, B, GND",
     f"TIA-485-A; ejemplo del cap. {cap('UART y RS-232')}"),
    ("I2C", 100e3, i2c_m, "hasta 112 direcciones", "SDA, SCL, GND",
     "UM10204; modo estándar, 400 pF"),
    ("SPI", 40e6, 0.1, "1 por CS", "SCLK, MOSI, MISO, CS, GND",
     f"cap. {cap('SPI.')} (regla tr·v/6)"),
    ("1-Wire", ow_bps, ow_m, "muchos (ROM de 64 bits)", "DQ, GND",
     f"cap. {cap('1-Wire')} (AN126, 10 sensores)"),
    ("I2S", i2s_bps, 0.1, "1 emisor por línea", "BCLK, WS, SD, GND",
     f"cap. {cap('I2S, TDM')} (44,1 kHz estéreo)"),
    ("CAN", 1e6, can[1000], "decenas (según transceptor)",
     "CANH, CANL, GND",
     "ISO 11898-2; alcance calculado"),
    ("USB FS", 12e6, 5, "127", "D+, D−, VBUS, GND", "USB 2.0"),
    ("Ethernet", 100e6, 100, "1 por puerto (conmutador)",
     "2 pares trenzados", "IEEE 802.3 100BASE-TX"),
    ("SDMMC 4 bits", 160e6, 0.1, "1 tarjeta", "CLK, CMD, D0-D3",
     f"cap. {cap('Ethernet y el bus')} (40 MHz × 4)"),
]


def velocidad(bps):
    if bps >= 1e6:
        return f"{num(bps / 1e6, 0 if bps >= 10e6 else 1)} Mbit/s"
    return f"{num(bps / 1e3, 0 if bps % 1000 == 0 else 1)} kbit/s"


def distancia(m):
    if m < 1:
        return f"≈ {num(m * 100, 0)} cm (pista)"
    return f"≈ {num(m, 0)} m"


r = {}
for i, (nombre, bps, m, nodos, hilos, base) in enumerate(BUSES):
    r[f"fila_{i}"] = (f"| {nombre} | {velocidad(bps)} | {distancia(m)}"
                      f" | {nodos} | {hilos} | {base} |")
r["i2c_m"] = f"≈ {num(i2c_m, 1)} m"
for k, v in can.items():
    r[f"can_{k}"] = f"≈ {num(v, 0)} m"

# ---- caudales que piden algunos sensores (bytes/s útiles)
pedidos = {
    "imu": 6 * 2 * 1000,            # 6 ejes de 16 bits a 1 kHz
    "audio": 48000 * 2 * 2,         # estéreo, 16 bits, 48 kHz
    "camara": 320 * 240 * 2 * 10,   # QVGA RGB565 a 10 imágenes/s
    "temp": 2 * 1,                  # 2 B por segundo
}
for k, v in pedidos.items():
    r[f"pide_{k}"] = (f"{num(v / 1e6, 2)} MB/s" if v >= 1e6
                      else f"{num(v / 1e3, 1)} kB/s" if v >= 1e3
                      else f"{num(v, 0)} B/s")
# I2C a 400 kHz: 9 bits por byte (ACK); techo sin direcciones
i2c_bs = 400e3 / 9
r["i2c_400_bs"] = f"≈ {num(i2c_bs / 1e3, 1)} kB/s"
r["imu_i2c_pct"] = f"≈ {num(pedidos['imu'] / i2c_bs * 100, 0)} %"
r["cam_spi40_pct"] = f"≈ {num(pedidos['camara'] / 5e6 * 100, 0)} %"
r["cam_i2c_veces"] = f"≈ {num(pedidos['camara'] / i2c_bs, 0)}"
# ---- ejercicios
# 3: capacidad de 15 m de cable de 60 pF/m
r["e3_pf"] = f"{num(15 * 60, 0)} pF"
# 5: CAN a 250 kbit/s con las mismas hipótesis
tb = 1 / 250e3
r["e5_can_250"] = f"≈ {num((0.75 * tb - 2 * T_TRX) / (2 * T_PROP), 0)} m"
# 6: IMU de 9 ejes por I2C a 400 kHz y 500 Hz
bits = (3 + 18) * 9 + 3
r["e6_bits"] = f"{bits}"
r["e6_bps"] = f"{num(bits * 500 / 1e3, 1)} kbit/s"
r["e6_pct"] = f"{num(bits * 500 / 400e3 * 100, 0)} %"
# 9: 12 nodos × 32 B cada 100 ms; RS-485 a 115 200 8N1 y CAN
pide9 = 12 * 32 / 0.100
r["e9_pide"] = f"{num(pide9, 0)} B/s"
r["e9_rs485_pct"] = f"≈ {num(pide9 / 11520 * 100, 0)} %"
tb300 = (2 * T_TRX + 2 * T_PROP * 300) / 0.75
r["e9_can_max"] = f"≈ {num(1 / tb300 / 1e3, 0)} kbit/s"
# hipótesis: trama estándar de 8 B con relleno en el peor caso,
# 135 bits; 32 B son 4 tramas
bits_can = 12 * 4 * 135 / 0.100
r["e9_can_bps"] = f"{num(bits_can / 1e3, 1)} kbit/s"
r["e9_can_pct"] = f"≈ {num(bits_can / 125e3 * 100, 0)} %"
print(json.dumps(r, ensure_ascii=False))
