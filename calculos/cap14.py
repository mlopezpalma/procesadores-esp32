"""Capítulo 14 (I2S, TDM y PDM): relojes, niveles, DMA y latencia.

Imprime un único JSON {clave: texto ya formateado} para el maquetador.
Fuentes de los datos (no son cálculos):
  - INMP441 (InvenSense DS-INMP441, rev. 1.1): 24 bits en complemento
    a dos, 64 relojes SCK por trama estéreo, sensibilidad -26 dBFS con
    94 dB SPL a 1 kHz, SNR 61 dBA, 2¹⁸ relojes de arranque;
  - ESP-IDF 5.5 (i2s_common.h, dma_types.h): por defecto 6 búferes de
    240 tramas; un descriptor de DMA admite como mucho 4092 bytes
    alineados a 4 (DMA_DESCRIPTOR_BUFFER_MAX_SIZE_4B_ALIGNED).
Hipótesis: la latencia de salida es el tiempo que tarda en sonar lo
que hay en todos los búferes llenos; la CPU escribe en cuanto hay un
búfer libre.
"""
import json
import math
import re

DMA_MAX = 4092                     # bytes por descriptor


def num(x, dec=1):
    return f"{x:.{dec}f}".replace(".", ",")


def miles(x, dec=0):
    s = f"{x:,.{dec}f}".replace(",", " ")
    return s.replace(".", ",")


r = {}
# --- relojes
casos = {"inmp": (16000, 2, 32), "tono": (44100, 2, 16),
         "tdm": (16000, 4, 16), "cd": (44100, 2, 32),
         "tdm8": (48000, 8, 32)}
for k, (fs, ranuras, bits) in casos.items():
    bclk = fs * ranuras * bits
    r[f"bclk_{k}"] = f"{num(bclk / 1e6, 4 if bclk % 1000 else 3)} MHz"
    r[f"relojes_{k}"] = f"{ranuras * bits}"
r["bclk_tdm8_mhz"] = num(48000 * 8 * 32 / 1e6, 3)
r["caudal_tono"] = f"{miles(44100 * 2 * 2)} B/s"
r["caudal_inmp"] = f"{miles(16000 * 4)} B/s"

# --- niveles del INMP441
fondo24 = 2 ** 23 - 1
r["pico_94"] = miles(fondo24 * 10 ** (-26 / 20))
r["spl_offset"] = f"{94 + 26} dB"
r["rango_24"] = f"≈ {num(6.02 * 24 + 1.76, 0)} dB"
r["rango_16"] = f"≈ {num(6.02 * 16 + 1.76, 0)} dB"
r["arranque_ms"] = f"≈ {num(2 ** 18 / 1.024e6 * 1000, 0)} ms"
r["spl_max_fs"] = f"{94 + 26} dB SPL"
r["db_por_bit"] = "≈ 6,02 dB"

# --- FFT del proyecto 14a
r["fft_res"] = f"{num(16000 / 512, 2)} Hz"
r["fft_bloque"] = f"{num(512 / 16000 * 1000, 0)} ms"
r["fft_nyquist"] = f"{miles(16000 / 2)} Hz"

# --- acumulador de fase (14b)
r["fase_res"] = f"≈ {num(44100 / 2 ** 32 * 1e6, 1)} µHz"
r["inc_440"] = miles(int(440 * 2 ** 32 / 44100))
r["muestras_periodo_440"] = f"≈ {num(44100 / 440, 1)}"

# --- DMA: búferes y latencia (16 kHz, 16 bits, estéreo: 4 B/trama)
FS, B_TRAMA = 16000, 4
configs = [(2, 64), (4, 64), (6, 240), (8, 511)]
for n, tramas in configs:
    k = f"{n}x{tramas}"
    r[f"bytes_{k}"] = f"{tramas * B_TRAMA} B"
    r[f"tbuf_{k}"] = f"{num(tramas / FS * 1000, 2)} ms"
    r[f"lat_{k}"] = f"{num(n * tramas / FS * 1000, 1)} ms"
    r[f"ram_{k}"] = f"{miles(n * tramas * B_TRAMA)} B"
r["max_tramas_16e"] = f"{DMA_MAX // 4}"
r["max_tramas_32e"] = f"{DMA_MAX // 8}"
r["max_tramas_24e"] = f"{(DMA_MAX // 8) // 3 * 3}"
r["lat_defecto_44k"] = f"{num(6 * 240 / 44100 * 1000, 1)} ms"
r["tbuf_defecto_44k"] = f"{num(240 / 44100 * 1000, 2)} ms"

# --- PDM y CIC
R, N = 64, 4
f_pdm = 16000 * R
r["f_pdm"] = f"{num(f_pdm / 1e6, 3)} MHz"
r["cic_ganancia"] = f"2²⁴ = {miles(R ** N)}"
r["cic_bits"] = f"{int(N * math.log2(R))}"


def cic_h(f, fs_out=16000):
    """|H| del CIC normalizado a 1 en continua."""
    x = math.pi * f / (fs_out * R)
    return (math.sin(R * x) / (R * math.sin(x))) ** N


for f in (1000, 4000, 8000):
    h = cic_h(f)
    r[f"cic_{f}"] = f"{num(h, 3)} ({num(20 * math.log10(h), 1)} dB)"
r["cic_alias_db"] = f"{num(20 * math.log10(cic_h(16000 + 1000)), 0)} dB"
r["ops_cic"] = f"{miles(N * f_pdm / 1e6, 1)} millones"

# --- ejercicios
r["e1_bclk"] = f"{num(48000 * 2 * 24 / 1e6, 3)} MHz"
r["e1_bclk32"] = f"{num(48000 * 2 * 32 / 1e6, 3)} MHz"
v = 0xA23C1F                                   # 24 bits del ejercicio 4
v = v - (1 << 24) if v & (1 << 23) else v
r["e4_valor"] = miles(v).replace("-", "−")
r["e4_frac"] = num(v / 2 ** 23, 3).replace("-", "−")
r["e5_dbfs"] = f"{num(20 * math.log10(1000 * math.sqrt(2) / 2 ** 23), 1)} dBFS"
r["e5_spl"] = f"≈ {num(20 * math.log10(1000 * math.sqrt(2) / 2 ** 23) + 120, 0)} dB SPL"
r["e6_bytes"] = f"{240 * 8} B"
r["e6_lat"] = f"{num(6 * 240 / 48000 * 1000, 0)} ms"
r["e6_total"] = f"{48000 * 10 // 1000}"
r["e6_tbuf"] = f"{num(120 / 48000 * 1000, 1)} ms"
r["e6_lat_nueva"] = f"{num(4 * 120 / 48000 * 1000, 0)} ms"
r["e9_lat"] = f"{num(3 * 160 / 48000 * 1000, 0)} ms"
r["e9_bytes"] = f"{160 * 8} B"
r["e9_tbuf"] = f"{num(160 / 48000 * 1000, 2)} ms"
r["e10_bclk"] = f"{num(16000 * 8 * 32 / 1e6, 3)} MHz"
r["e11_res"] = f"{num(44100 / 1024, 1)} Hz"
r["e11_t"] = f"{num(1024 / 44100 * 1000, 1)} ms"

r = {k: re.sub(r"(?<![\w])-(?=\d)", "−", v) for k, v in r.items()}
print(json.dumps(r, ensure_ascii=False))
