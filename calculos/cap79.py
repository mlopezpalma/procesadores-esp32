"""Capítulo 79 — Panel domótico táctil: números calculados.

Fuentes de los datos (no calculados):
- Waveshare ESP32-S3-Touch-LCD-4.3 (waveshare_rgb_lcd_port.h, igual que cap36): 800 × 480, diagonal de 4,3",
  PCLK 16 MHz, márgenes 4/8/8 en horizontal y en vertical; RGB565 (2 B/píxel).
- esp_lcd_panel_rgb.h de ESP-IDF 5.5.6: con bounce_buffer_size_px ≠ 0 el controlador reserva DOS búferes de rebote.
- Proyecto 79a: búfer de LVGL de 40 líneas, LV_MEM_SIZE = 96 KB, LV_DEF_REFR_PERIOD = 33 ms, temporizador de 100 ms,
  cola de 32 mensajes de 64 + 192 B, espera de confirmación de 3000 ms, historial de 288 puntos (paso de 300 s).
- Compilación (evidencia-compilacion.json): RAM estática y flash del entorno waveshare43.
- Simulador del PC (calculos/cap79_simulador.json, lo escribe figuras/79_simulador.py): memoria de LVGL medida.
SUPUESTOS (marcados en el texto): 40 MB/s de escritura útil de la CPU en la PSRAM; 6 ms para dibujar una franja.
Imprime un único JSON {clave: texto ya formateado}.
"""
import json
import math
from pathlib import Path

AQUI = Path(__file__).resolve().parent
LIBRO = AQUI.parents[1]


def es(x, dec=1):
    return f"{x:,.{dec}f}".replace(",", " ").replace(".", ",").replace("-", "−")


def ent(x):
    return es(x, 0)


r = {}
W, H, BPP = 800, 480, 2
PCLK = 16e6
HT, VT = W + 4 + 8 + 8, H + 4 + 8 + 8
fps_panel = PCLK / (HT * VT)
r["fps_panel"] = "≈ " + es(fps_panel, 1) + " fotogramas/s"
fb = W * H * BPP
r["fb_bytes"] = ent(fb) + " B"
r["fb_kib"] = "≈ " + es(fb / 1024, 0) + " KiB"
r["fb_dos"] = ent(2 * fb) + " B"
r["dma_psram"] = "≈ " + es(fb * fps_panel / 1e6, 1) + " MB/s"
rebote = 2 * W * 10 * BPP
r["rebote_bytes"] = ent(rebote) + " B"
LINEAS = 40
buf = W * LINEAS * BPP
r["buf_lineas"] = str(LINEAS)
r["buf_bytes"] = ent(buf) + " B"
r["buf_dos"] = ent(2 * buf) + " B"
r["franjas"] = str(H // LINEAS)
REFR = 33
r["fps_lvgl_max"] = "≈ " + es(1000 / REFR, 1) + " fotogramas/s"
r["fps_tope"] = "≈ " + es(min(1000 / REFR, fps_panel), 1) + " fotogramas/s"
# hipótesis: copia a PSRAM y dibujo por franja
BW_PSRAM = 40e6
T_DIBUJO = 6e-3
t_copia_franja = buf / BW_PSRAM
t_copia_total = fb / BW_PSRAM
r["t_copia_franja"] = "≈ " + es(t_copia_franja * 1e3, 1) + " ms"
r["t_copia_total"] = "≈ " + es(t_copia_total * 1e3, 1) + " ms"
t_pantalla = (H // LINEAS) * (T_DIBUJO + t_copia_franja)
r["t_pantalla"] = "≈ " + es(t_pantalla * 1e3, 0) + " ms"
r["fps_pantalla"] = "≈ " + es(1 / t_pantalla, 1) + " fotogramas/s"
# con dos búferes y copia síncrona: no se solapa nada, el tiempo es el mismo
r["fps_pantalla_dos"] = r["fps_pantalla"]
# un interruptor de 72 × 40 px
bw, bh = 72, 40
t_boton = bw * bh * BPP / BW_PSRAM
r["t_boton"] = "≈ " + es(t_boton * 1e6, 0) + " µs"
# densidad y tamaño físico de los elementos táctiles
ppp = math.hypot(W, H) / 4.3
r["ppp"] = "≈ " + es(ppp, 0) + " píxeles por pulgada"
r["mm_px"] = "≈ " + es(25.4 / ppp, 3) + " mm"
r["sw_mm"] = f"≈ {es(bw * 25.4 / ppp, 1)} × {es(bh * 25.4 / ppp, 1)} mm"
r["fila_mm"] = "≈ " + es(74 * 25.4 / ppp, 1) + " mm"
# memoria
LV_MEM = 96 * 1024
r["lv_mem"] = ent(LV_MEM) + " B"
COLA = 32 * (64 + 192)
r["cola_bytes"] = ent(COLA) + " B"
r["cola_ritmo"] = ent(32 / 0.1) + " mensajes/s"
PUNTOS = 86400 // 300
r["hist_puntos"] = str(PUNTOS)
r["hist_bytes_sensor"] = ent(PUNTOS * 2) + " B"
r["chart_bytes"] = ent(2 * PUNTOS * 4) + " B"
ev = json.loads((LIBRO / "evidencia-compilacion.json").read_text())
fila = next(x for x in ev["resultados"] if x["proyecto"] == "79a-panel-domotico" and x["entorno"] == "waveshare43")
ram, ram_tot = fila["ram"]
fl, fl_tot = fila["flash"]
r["ram_estatica"] = ent(ram) + " B"
r["ram_total"] = ent(ram_tot) + " B"
r["ram_pct"] = "≈ " + es(100 * ram / ram_tot, 0) + " %"
r["flash_app"] = ent(fl) + " B"
r["flash_pct"] = "≈ " + es(100 * fl / fl_tot, 0) + " %"
r["flash_part"] = ent(fl_tot) + " B"
sram_dinamica = buf + rebote + COLA
r["sram_dinamica"] = ent(sram_dinamica) + " B"
sim = json.loads((AQUI / "cap79_simulador.json").read_text())
r["sim_usada"] = ent(sim["lv_mem_usada"]) + " B"
r["sim_max"] = ent(sim["lv_mem_max"]) + " B"
r["sim_total"] = ent(sim["lv_mem_total"]) + " B"
r["sim_margen"] = "≈ " + es(100 * sim["lv_mem_max"] / sim["lv_mem_total"], 0) + " %"
r["sim_punteros"] = str(sim["punteros"]) + " B"
# mensajes
orden = '{"state":"ON","brightness":128}'
tema = "zigbee2mqtt/salon/lampara/set"
r["orden_bytes"] = ent(len(orden)) + " B"
r["orden_tema_bytes"] = ent(len(tema)) + " B"
r["espera_s"] = "3 s"
r["millis_dias"] = "≈ " + es(2**32 / 1000 / 86400, 1) + " días"
r["v_led_opto"] = es(5 - 3.3, 1) + " V"
# --- ejercicios ---
r["e1_ciclos"] = ent(HT * VT)
t0 = 4294966000
r["e4_t0"] = ent(t0)
r["e4_suma"] = ent(t0 + 3000)
r["e4_vence"] = ent((t0 + 3000) % 2**32)
r["e4_complemento"] = ent(2**32 - t0)
r["e4_resta"] = ent(((t0 + 3000) % 2**32 - t0) % 2**32)
r["dos32"] = ent(2**32)
s1 = [120, 126, 131]   # décimas de 12,0, 12,6 y 13,1 °C, paso 120 (10:00–10:04:59)
r["e5_paso1"] = str((10 * 3600 + 30) // 300)
r["e5_paso2"] = str((10 * 3600 + 5 * 60 + 10) // 300)
r["e5_suma"] = str(sum(s1))
r["e5_media"] = str(int(sum(s1) / len(s1)))     # división entera de C: trunca
r["e5_media_real"] = es(sum(s1) / len(s1), 2)
FILA, SEP, PAD, ALTO_TAB = 74, 6, 8, 432
for n in (5, 6):
    r[f"e6_alto{n}"] = ent(n * FILA + (n - 1) * SEP + 2 * PAD) + " px"
r["e6_alto_tab"] = ent(ALTO_TAB) + " px"
r["e6_suscripciones"] = str(12 + 2)
r["e10_t"] = r["t_pantalla"]
r["e10_frames"] = ent(0.3 * 30)
r["e10_t_obj"] = "≈ " + es(1000 / 30, 1) + " ms"
ppp_cyd = math.hypot(320, 240) / 2.8
r["e11_ppp_cyd"] = "≈ " + es(ppp_cyd, 0) + " píxeles por pulgada"
r["e11_48_panel"] = "≈ " + es(48 * 25.4 / ppp, 1) + " mm"
r["e11_48_cyd"] = "≈ " + es(48 * 25.4 / ppp_cyd, 1) + " mm"
r["e11_cyd_px"] = f"≈ {es(bw / ppp * ppp_cyd, 0)} × {es(bh / ppp * ppp_cyd, 0)} px"
print(json.dumps(r, ensure_ascii=False, indent=1))
