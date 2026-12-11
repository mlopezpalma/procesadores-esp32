"""Capítulo 56 (USB como dispositivo, S2/S3): caudales, latencias y
tamaños de los informes y descriptores.

Imprime un único JSON {clave: texto ya formateado} para el maquetador.
Datos y fuentes:
  - full speed: tramas de 1 ms; bulk, como mucho 19 transacciones de
    64 B por trama (USB 2.0, tabla 5-9; igual que calculos/cap17.py);
  - interrupción full speed: 64 B por transacción como mucho y
    bInterval = 1 ms en el HID del núcleo (USBHID.cpp, último
    argumento de TUD_HID_INOUT_DESCRIPTOR);
  - informes (hid.h de TinyUSB): teclado 8 B, ratón 5 B, mando 11 B,
    más 1 B de identificador de informe (USBHID.h);
  - teclado: write() = press() + release(); una mayúscula añade la
    pulsación y la suelta de Mayús (USBHIDKeyboard.cpp);
  - MIDI de 5 pines: 31 250 baudios, 1 bit de inicio, 8 de datos y 1
    de parada (MIDI 1.0); USB-MIDI: 4 B por evento (USB MIDI 1.0);
  - MSC: CONFIG_TINYUSB_MSC_BUFSIZE = 4096 (sdkconfig del S3) y
    sectores de 512 B;
  - consumo declarado: usb_power_ma(500) en USB.cpp; bMaxPower va en
    unidades de 2 mA (USB 2.0, 9.6.3);
  - MS OS 2.0: tamaños de usbdisp/msos20.py (se importa).
Hipótesis: bus sin otros dispositivos y host que pide sin pausa (cotas
superiores); lo medido en placa se escribe aparte.
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "python"))
from usbdisp import msos20  # noqa: E402


def num(x, dec=1):
    s = f"{x:,.{dec}f}"
    return s.replace(",", " ").replace(".", ",").replace(" ", ".")


r = {}
bulk = 19 * 64 / 1e-3                       # B/s
r["bulk_kbs"] = f"{num(bulk / 1e3, 0)} kB/s"
r["bulk_1mb_s"] = f"≈ {num(2**20 / bulk, 2)} s"
r["uart_1mb_s"] = f"≈ {num(2**20 * 10 / 115200, 0)} s"
r["cdc_vs_uart"] = f"≈ {num(bulk / (115200 / 10), 0)}"
# HID: un informe por trama de 1 ms como mucho
r["hid_informes_s"] = "1.000"
r["hid_latencia_media"] = "≈ 0,5 ms"
r["hid_latencia_max"] = "1 ms"
r["tecl_min_s"] = f"{num(1000 / 2, 0)}"     # 2 informes por letra
r["tecl_may_s"] = f"{num(1000 / 4, 0)}"     # 4 con Mayús
texto = "Hola desde el ESP32: 56a\n"
inf = sum(4 if (c.isupper() or c in ':') else 2 for c in texto)
r["tecl_56a_informes"] = f"{inf}"
r["tecl_56a_ms"] = f"≈ {num(inf * 1.0, 0)} ms"
r["tam_teclado"] = "9 B"
r["tam_raton"] = "6 B"
r["tam_mando"] = "12 B"
# ratón de 56a: 12 px por informe cada 10 ms
v = 12 / 0.010
r["raton_px_s"] = f"{num(v, 0)} px/s"
r["raton_1920_s"] = f"≈ {num(1920 / v, 1)} s"
r["zona_muerta_pct"] = f"≈ {num(300 / 2048 * 100, 1)} %"
# mando de 56b a 200 Hz con informe de 12 B
r["mando_bs"] = f"{num(200 * 12 / 1e3, 1)} kB/s"
r["mando_pct"] = f"≈ {num(200 * 12 / (1000 * 64) * 100, 1)} %"
# MIDI
din = 31250 / 10
r["midi_din_bs"] = f"{num(din, 0)} B/s"
r["midi_din_nota_ms"] = f"≈ {num(3 / din * 1e3, 2)} ms"
r["midi_din_notas_s"] = f"≈ {num(din / 3, 0)}"
r["midi_usb_por_paquete"] = f"{64 // 4}"
r["midi_usb_eventos_s"] = f"≈ {num(bulk / 4, 0)}"
r["midi_bend_paso"] = f"{2**14}"
r["midi_56e_umbral_pct"] = f"≈ {num(64 / 8192 * 100, 2)} %"
# MSC
r["msc_sectores_llamada"] = f"{4096 // 512}"
r["spi_20_mbs"] = f"{num(20e6 / 8 / 1e6, 1)} MB/s"
r["msc_100mb_s"] = f"≈ {num(100 * 2**20 / bulk, 0)} s"
r["sd_32gb_sectores"] = f"{num(32e9 / 512, 0)}"
r["lba32_max_tb"] = f"≈ {num(2**32 * 512 / 1e12, 1)} TB"
# consumo declarado
r["bmaxpower"] = f"{500 // 2}"
# MS OS 2.0
d = msos20.construir("{37415076-49AB-4F0D-B93F-4C4E9D39987A}")
partes = {x["tipo"]: x["largo"] for x in msos20.analizar(d)}
r["msos_total"] = f"{len(d)} B"
r["msos_total_hex"] = f"0x{len(d):02X}"
r["msos_prop"] = f"{partes['propiedad del registro']} B"
r["msos_fijo"] = f"{len(d) - partes['propiedad del registro']} B"
r["guid_bytes"] = f"{(38 + 2) * 2} B"
# ---- ejercicios
r["e3_1ms"] = f"{num(12 / 0.001, 0)} px/s"
sect = 8e9 / 512
r["e5_sectores"] = f"{num(sect, 0)}"
r["e5_llamadas"] = f"{num(sect / 8, 0)}"
r["e5_ultimo"] = f"{num(sect - 1, 0)}"
caudal = 4 * 2 * 20000
r["e11_kbs"] = f"{num(caudal / 1e3, 0)} kB/s"
r["e11_uart_kbs"] = f"{num(921600 / 10 / 1e3, 2)} kB/s"
r["e11_uart_pct"] = f"≈ {num(caudal / (921600 / 10) * 100, 0)} %"
r["e11_bulk_pct"] = f"≈ {num(caudal / bulk * 100, 1)} %"
r["e11_margen"] = f"≈ {num((bulk - caudal) / 1e3, 0)} kB/s"
r["e12_llamadas_1mb"] = f"{num(2**20 / 4096, 0)}"
print(json.dumps(r, ensure_ascii=False))
