"""Capítulo 12 (SPI): caudal, DMA, pantalla, flash e integridad de señal.

Imprime un único JSON {clave: texto ya formateado} para el maquetador.
Hipótesis declaradas (no son medidas):
  - un bit por flanco de reloj y por línea de datos; sin huecos entre
    bytes dentro de una transacción (el periférico los envía seguidos);
  - sin DMA, el controlador mueve como mucho 64 B por transacción
    (SOC_SPI_MAXIMUM_BUFFER_SIZE de soc_caps.h, ESP-IDF 5.5; 72 en S2);
  - cada transacción cuesta un tiempo fijo de software T_FIJO
    (preparar registros, lanzar, esperar el fin): 5 µs, valor supuesto;
  - con DMA, un único bloque de 4096 B con el mismo coste fijo;
  - velocidad de propagación en FR-4 ≈ 15 cm/ns (εr efectiva ≈ 4).
"""
import json

T_FIJO = 5e-6          # s por transacción (hipótesis)
BLOQUE_CPU = 64        # B, búfer del controlador
BLOQUE_DMA = 4096      # B, un bloque de DMA
V_PISTA = 15.0         # cm/ns


def num(x, dec=1):
    """Número con coma decimal."""
    return f"{x:.{dec}f}".replace(".", ",")


def caudal(f, lineas=1):
    """Bytes/s teóricos con el reloj f y `lineas` líneas de datos."""
    return f * lineas / 8


def caudal_bloque(f, bloque):
    """Bytes/s útiles con bloques de `bloque` B y coste fijo."""
    return bloque / (bloque * 8 / f + T_FIJO)


r = {}
for mhz in (1, 10, 20, 40, 80):
    f = mhz * 1e6
    r[f"caudal_{mhz}"] = f"{num(caudal(f) / 1e6, 3 if mhz == 1 else 2)} MB/s"
    r[f"qspi_{mhz}"] = f"{num(caudal(f, 4) / 1e6, 2)} MB/s"
    sin = caudal_bloque(f, BLOQUE_CPU)
    con = caudal_bloque(f, BLOQUE_DMA)
    d = 3 if mhz == 1 else 2
    r[f"sin_dma_{mhz}"] = f"≈ {num(sin / 1e6, d)} MB/s"
    r[f"con_dma_{mhz}"] = f"≈ {num(con / 1e6, d)} MB/s"
    r[f"ef_sin_dma_{mhz}"] = f"≈ {num(100 * sin / caudal(f), 0)} %"
    r[f"ef_con_dma_{mhz}"] = f"≈ {num(100 * con / caudal(f), 0)} %"

r["t_fijo"] = f"{num(T_FIJO * 1e6, 0)} µs"
r["bloque_cpu"] = f"{BLOQUE_CPU} B"
r["bloque_dma"] = f"{BLOQUE_DMA} B"
r["t_64b_40"] = f"{num(64 * 8 / 40e6 * 1e6, 1)} µs"
# 64 B a 40 MHz duran 12,8 µs: el coste fijo es una fracción notable

# pantalla 240 × 240 a 16 bits por píxel, a 40 MHz
px = 240 * 240
bytes_pant = px * 2
t_pant = bytes_pant * 8 / 40e6
r["pant_bytes"] = f"{bytes_pant:,} B".replace(",", ".")
r["pant_ms"] = f"≈ {num(t_pant * 1e3, 1)} ms"
r["pant_fps"] = f"≈ {num(1 / t_pant, 0)} imágenes/s"
r["pant_trans_cpu"] = f"{bytes_pant // BLOQUE_CPU}"
t_pant_cpu = bytes_pant / caudal_bloque(40e6, BLOQUE_CPU)
r["pant_ms_cpu"] = f"≈ {num(t_pant_cpu * 1e3, 1)} ms"

# lectura de 4 KB de una flash W25Q: orden 0x03 + 3 B de dirección
b_flash = 1 + 3 + 4096
t_flash = b_flash * 8 / 40e6
r["flash_us"] = f"≈ {num(t_flash * 1e6, 0)} µs"
t_flash20 = b_flash * 8 / 20e6
r["flash_us_20"] = f"≈ {num(t_flash20 * 1e6, 0)} µs"

# periodos
for mhz in (10, 20, 40, 80):
    r[f"periodo_{mhz}"] = f"{num(1e3 / mhz, 1)} ns"
    r[f"semiperiodo_{mhz}"] = f"{num(0.5e3 / mhz, 2)} ns"

# integridad de señal: longitud crítica ≈ tr·v/6
for tr in (1, 2, 5):
    r[f"lcrit_{tr}ns"] = f"≈ {num(tr * V_PISTA / 6, 1)} cm"
r["v_pista"] = f"≈ {num(V_PISTA, 0)} cm/ns"
# retardo de ida y vuelta de MISO con 30 cm de cable
L = 30.0
ida_vuelta = 2 * L / V_PISTA
r["ida_vuelta_30cm"] = f"≈ {num(ida_vuelta, 0)} ns"
r["frac_semiperiodo_40"] = (
    f"≈ {num(100 * ida_vuelta / (0.5e3 / 40), 0)} %")

# ---- números de los ejercicios
# ej. 1: 4096 B a 20 MHz en un hilo
r["e1_us"] = f"{num(4096 * 8 / 20e6 * 1e6, 1)} µs"
# ej. 5: un bloque de 64 B a 20 MHz con el coste fijo
t_b = 64 * 8 / 20e6
r["e5_bloque_us"] = f"{num(t_b * 1e6, 1)} µs"
r["e5_total_us"] = f"{num((t_b + T_FIJO) * 1e6, 1)} µs"
# ej. 6: pantalla 320 × 240 a 16 bits y 40 MHz
b320 = 320 * 240 * 2
r["e6_bytes"] = f"{b320:,} B".replace(",", ".")
r["e6_ms"] = f"≈ {num(b320 * 8 / 40e6 * 1e3, 2)} ms"
r["e6_fps"] = f"≈ {num(40e6 / (b320 * 8), 1)} imágenes/s"
# ej. 7: 4096 B por QSPI a 80 MHz (solo datos) y con orden 0xEB
r["e7_us"] = f"{num(4096 * 8 / (4 * 80e6) * 1e6, 1)} µs"
r["e7_1hilo_us"] = f"{num(4096 * 8 / 80e6 * 1e6, 1)} µs"
# ej. 8: tres 74HC595 en cadena a 10 MHz
r["e8_us"] = f"{num(24 / 10e6 * 1e6, 1)} µs"
r["e8_hz"] = f"≈ {num(1 / (24 / 10e6 + T_FIJO) / 1e3, 0)} kHz"
# ej. 9: lectura por MISO con 30 cm de cable; tV supuesto de 8 ns
TV = 8.0
for mhz in (20, 40):
    margen = 0.5e3 / mhz - (ida_vuelta + TV)
    r[f"e9_margen_{mhz}"] = f"{num(margen, 1)} ns"
r["e9_necesario"] = f"{num(ida_vuelta + TV, 0)} ns"
fmax = 0.5e3 / (ida_vuelta + TV)     # MHz
r["e9_fmax"] = f"≈ {num(fmax, 0)} MHz"

print(json.dumps(r, ensure_ascii=False))
