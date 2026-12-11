"""Capítulo 3 — Por dentro del chip: números calculados.

Imprime un único JSON {clave: texto ya formateado} que el maquetador
sustituye como {=cap03.clave}.

Fuentes:
- Rangos de direcciones: soc/soc.h de ESP-IDF 5.5.6 (la versión que usa
  el núcleo 3.3.13), macros SOC_IRAM_LOW/HIGH y SOC_DRAM_LOW/HIGH de
  cada chip. Se copian aquí con su valor literal.
- SRAM interna: investigacion/variantes.json.
- Reloj y modo de la flash: manifiesto de placa de pioarduino 55.03.313
  (boards/esp32dev.json: 40 MHz, dio; esp32-c3-devkitm-1.json:
  80 MHz, qio).
- Línea de caché de 32 bytes: manual técnico del ESP32 v5.9 (3.3.4) y del
  ESP32-C3 v1.4 (3.3.3.2), «block size of 32 bytes».
"""
import json
import math
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
V = {d["variante"]: d for d in json.loads(
    (RAIZ / "investigacion" / "variantes.json").read_text("utf-8"))}


def num(x, dec=2):
    return f"{x:.{dec}f}".replace(".", ",")


def ap(x, dec=2):
    signo = "" if math.isclose(round(x, dec), x, rel_tol=1e-12) else "≈ "
    return signo + num(x, dec)


def miles(x):
    return f"{int(round(x)):,}".replace(",", " ")


# (IRAM_LOW, IRAM_HIGH, DRAM_LOW, DRAM_HIGH) según soc.h
SOC = {
    "ESP32": (0x40080000, 0x400AA000, 0x3FFAE000, 0x40000000),
    "ESP32-S3": (0x40370000, 0x403E0000, 0x3FC88000, 0x3FD00000),
    "ESP32-C3": (0x4037C000, 0x403E0000, 0x3FC80000, 0x3FCE0000),
    "ESP32-C6": (0x40800000, 0x40880000, 0x40800000, 0x40880000),
    "ESP32-H2": (0x40800000, 0x40850000, 0x40800000, 0x40850000),
}
R = {}
for chip, (il, ih, dl, dh) in SOC.items():
    k = chip.replace("ESP32-", "").replace("ESP32", "esp32").lower()
    R[f"iram_{k}"] = f"{miles((ih - il) / 1024)} KiB"
    R[f"dram_{k}"] = f"{miles((dh - dl) / 1024)} KiB"
    R[f"sram_json_{k}"] = f"{V[chip]['sram_interna']['valor']} KB"
# Zona DIRAM (la misma SRAM vista por los dos buses), según soc.h
DIRAM = {"esp32": (0x400A0000, 0x400C0000, 0x3FFE0000, 0x40000000),
         "c3": (0x40380000, 0x403E0000, 0x3FC80000, 0x3FCE0000)}
for k, (il, ih, dl, dh) in DIRAM.items():
    assert ih - il == dh - dl
    R[f"diram_{k}"] = f"{miles((ih - il) / 1024)} KiB"
R["offset_c3"] = f"0x{0x40380000 - 0x3FC80000:X}"
R["dir_ejemplo_d"] = "0x3FC90000"
R["dir_ejemplo_i"] = f"0x{0x3FC90000 + 0x40380000 - 0x3FC80000:X}"
# Flash: caudal bruto = f_reloj · líneas de datos
for clave, f, lineas in (("esp32", 40e6, 2), ("c3", 80e6, 4)):
    mbs = f * lineas / 8 / 1e6
    R[f"flash_{clave}_mbs"] = f"{ap(mbs, 0)} MB/s"
# Ciclos de CPU por byte de flash y coste de llenar una línea de 32 B
for clave, f, lineas, fcpu in (("esp32", 40e6, 2, 240e6),
                               ("c3", 80e6, 4, 160e6)):
    cpb = fcpu / (f * lineas / 8)
    R[f"ciclos_byte_{clave}"] = ap(cpb, 0)
    R[f"linea32_{clave}"] = f"{ap(32 * cpb, 0)} ciclos"
# DMA: 4 KiB por SPI a 10 MHz y ciclos de CPU libres a 160 MHz
t = 4096 * 8 / 10e6
R["dma_spi_t"] = f"{ap(t * 1e3, 2)} ms"
R["dma_ciclos_libres"] = miles(t * 160e6)
# Sin DMA, una interrupción por byte de UART a 115 200 baudios
R["irq_uart_por_s"] = miles(115200 / 10)
# GPIO: frecuencia máxima de conmutación si cada escritura cuesta n ciclos
for n in (2, 10):
    R[f"gpio_{n}c_240"] = f"{ap(240 / (2 * n), 1)} MHz"
# Ejercicio 1: reparto de los 520 KB del ESP32 según soc.h
cache = (0x40080000 - 0x40070000) // 1024      # SOC_CACHE_PRO/APP
iram_solo = (0x400A0000 - 0x40080000) // 1024  # IRAM sin DIRAM
solape = (0x400AA000 - 0x400A0000) // 1024     # DIRAM dentro de IRAM
dram = (0x40000000 - 0x3FFAE000) // 1024
R["cache_esp32"] = f"{cache} KiB"
R["iram_solo_esp32"] = f"{iram_solo} KiB"
R["solape_esp32"] = f"{solape} KiB"
R["suma_esp32"] = f"{dram + iram_solo + cache} KiB"
# Ejercicio 5: línea de 64 bytes en el C3
R["linea64_c3"] = f"{64 * 4} ciclos"
# Ejercicio 8: ocupación del bus SPI con 4 KiB cada 20 ms
R["spi_ocupacion"] = f"{ap(100 * t / 0.020, 1)} %"
# Ejercicio 10: 1 MHz por programa a 240 MHz
R["ciclos_periodo_1mhz"] = "240"
# Ejercicio: 300 KiB libres y búferes de 4 KiB
R["buf_4k"] = str(300 // 4)
print(json.dumps(R, ensure_ascii=False))
