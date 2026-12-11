"""Capítulo 17 (USB): tiempos de bit, relleno, caudal y comparación
con la UART del conversor USB-serie.

Imprime un único JSON {clave: texto ya formateado} para el maquetador.
Datos y fuentes (USB 2.0, capítulos 5, 7 y 8):
  - full speed: 12 Mbit/s ± 0,25 %; trama (SOF) cada 1 ms;
  - SYNC 8 bits, PID 8 bits, EOP de 3 bits (2 de SE0 y 1 de J);
  - tóken: PID + 11 bits + CRC5; datos: PID + carga + CRC16;
  - bulk full speed: como mucho 19 transacciones de 64 B por trama
    (tabla 5-9 de la especificación);
  - relleno: un 0 tras seis unos seguidos.
Hipótesis: UART 8N1 (10 bits por byte); velocidad de grabación de
PlatformIO 460 800 baudios (campo upload.speed de esp32dev.json) y sin
compresión, que en la práctica esptool sí usa.
"""
import json

F = 12e6


def num(x, dec=1):
    s = f"{x:,.{dec}f}"
    return s.replace(",", " ").replace(".", ",").replace(" ", ".")


r = {}
tb = 1 / F
r["t_bit"] = f"≈ {num(tb * 1e9, 1)} ns"
r["tol"] = "± 0,25 %"
# deriva entre emisor y receptor, los dos en el extremo de su
# tolerancia, a lo largo de 7 bits (el tramo más largo sin cambio)
deriva = 7 * 2 * 0.0025
r["deriva_7"] = f"{num(deriva, 3)} bits"
r["deriva_bit"] = f"{num(2 * 0.25, 1)} %"
r["deriva_7_pct"] = f"{num(deriva * 100, 1)} %"
r["relleno_peor"] = f"≈ {num(100 / 6, 1)} %"
r["relleno_peor_bits"] = "7 por cada 6"
r["bruto_mbs"] = f"{num(F / 8 / 1e6, 2)} MB/s"
# bulk: 19 transacciones de 64 B por trama de 1 ms
bulk = 19 * 64 / 1e-3
r["bulk_kbs"] = f"{num(bulk / 1e3, 0)} kB/s"
r["bulk_pct"] = f"≈ {num(bulk / (F / 8) * 100, 0)} %"
# bits de una transacción bulk OUT de 64 B, sin relleno ni pausas
tok = 8 + 8 + 11 + 5 + 3
dat = 8 + 8 + 64 * 8 + 16 + 3
hs = 8 + 8 + 3
r["bits_token"] = f"{tok}"
r["bits_datos64"] = f"{dat}"
r["bits_hs"] = f"{hs}"
r["bits_trans"] = f"{tok + dat + hs}"
r["ef_trans"] = f"≈ {num(64 * 8 / (tok + dat + hs) * 100, 0)} %"
r["us_trans"] = f"≈ {num((tok + dat + hs) * tb * 1e6, 1)} µs"
# UART del conversor: bytes/s con 8N1
for b in (115200, 460800, 921600):
    r[f"uart_{b}"] = f"{num(b / 10 / 1e3, 1)} kB/s"
r["uart_vs_bulk"] = f"≈ {num(bulk / (921600 / 10), 0)}"
# grabar 1 MB a 460 800 baudios sin compresión
r["grabar_1mb"] = f"≈ {num(1024 * 1024 * 10 / 460800, 1)} s"
r["sof_por_s"] = "1.000"
# ejercicio: 115 200 baudios, cuánto tarda un texto de 2 KB
r["e_2kb_ms"] = f"≈ {num(2048 * 10 / 115200 * 1e3, 0)} ms"
# ejercicio: carga de 8 B (SETUP): bits del paquete de datos
r["bits_setup"] = f"{8 + 8 + 8 * 8 + 16 + 3}"
r["us_setup"] = f"≈ {num((8 + 8 + 64 + 16 + 3) * tb * 1e6, 2)} µs"
# ejercicio 9: 6 ejes × 2 B + 4 B de tiempo + 2 B de separación, 1 kHz
pide = (6 * 2 + 4 + 2) * 1000
r["e9_bytes"] = f"{6 * 2 + 4 + 2} B"
r["e9_pide"] = f"{num(pide / 1e3, 0)} kB/s"
for b in (115200, 460800, 921600):
    r[f"e9_uso_{b}"] = f"≈ {num(pide / (b / 10) * 100, 0)} %"
r["e9_uso_bulk"] = f"≈ {num(pide / bulk * 100, 1)} %"
# ejercicio 5: 2 KB por bulk al techo de la especificación
r["e5_bulk_ms"] = f"≈ {num(2048 / bulk * 1e3, 1)} ms"
# ejercicio 10: deriva en 20 bits sin relleno
r["deriva_20"] = f"{num(20 * 2 * 0.0025, 2)} bits"
# ejercicio 12: muestras por bit
for f in (24e6, 16e6, 48e6):
    r[f"mpb_{int(f / 1e6)}"] = f"{num(f / F, 2)}"
print(json.dumps(r, ensure_ascii=False))
