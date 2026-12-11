"""Capítulo 71 (El ESP32 y los modelos de lenguaje): memoria del TLS,
tokens de imagen, tamaños de audio y de mensajes, coste por petición
y coste mensual de cada proyecto.

Imprime un único JSON {clave: texto ya formateado} para el maquetador.
Datos y fuentes:
  - precios: python/llm/precios.py (tabla «Model pricing» de
    platform.claude.com/docs/en/about-claude/pricing, consultada el
    2026-12-03), que se importa;
  - tokens de una imagen: ⌈ancho/28⌉ · ⌈alto/28⌉, con un máximo de
    2576 px en el lado largo y 4784 tokens en los modelos Claude 4.7 y
    posteriores (platform.claude.com/docs/en/build-with-claude/vision,
    «Resolution and token cost»);
  - 286 tokens de sistema por usar herramientas en Sonnet 5.5 y Haiku
    5.5 (misma página de precios, «Tool use pricing»);
  - búfer de TLS: CONFIG_MBEDTLS_SSL_MAX_CONTENT_LEN=16384 en el
    sdkconfig de framework-arduinoespressif32-libs 3.3.13 (esp32,
    esp32s3...), uno de entrada y otro de salida;
  - límite de 128 MB por petición de Messages
    (platform.claude.com/docs/en/api/overview).
Los tokens de texto de cada escenario son HIPÓTESIS (no se han medido
con la API): se dicen en el capítulo y se pueden cambiar aquí.
"""
import json
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "python"))
from llm import precios  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _escenarios70 import ESCENARIOS as ESC  # noqa: E402
from _escenarios70 import HERR_DEF, tokens_imagen  # noqa: E402


def num(x, dec=1):
    s = f"{x:,.{dec}f}"
    return s.replace(",", " ").replace(".", ",").replace(" ", ".")


def dolares(x):
    if x >= 1:
        return f"{num(x, 2)} $"
    if x >= 0.01:
        return f"{num(x, 3)} $"
    return f"{num(x, 5)} $"


r = {}
S, H = "claude-sonnet-5-5", "claude-haiku-5-5"

# --- precios con su fecha --------------------------------------------
t = precios.PRECIOS
r["fecha_precios"] = "3 de diciembre de 2026"
r["sonnet_entrada"] = f"{num(t[S].entrada, 2)} $"
r["sonnet_salida"] = f"{num(t[S].salida, 2)} $"
r["haiku_entrada"] = f"{num(t[H].entrada, 2)} $"
r["haiku_salida"] = f"{num(t[H].salida, 2)} $"
r["opus_entrada"] = f"{num(t['claude-opus-5-5'].entrada, 2)} $"
r["opus_salida"] = f"{num(t['claude-opus-5-5'].salida, 2)} $"
r["sonnet_vs_haiku"] = f"{num(t[S].entrada / t[H].entrada, 0)}"

# --- memoria del TLS -------------------------------------------------
tls = 16384
r["tls_buf"] = f"{tls} B"
r["tls_total"] = f"≈ {num(2 * tls / 1024, 0)} KiB"

# --- tamaño de una respuesta JSON (ejemplo de 60 palabras) -----------
texto60 = " ".join(["palabra"] * 60)   # 60 palabras de 7 letras
ej = {"id": "msg_01AbCdEfGhIjKlMnOpQrStUv", "type": "message",
      "role": "assistant", "model": S,
      "content": [{"type": "text", "text": texto60}],
      "stop_reason": "end_turn", "stop_sequence": None,
      "usage": {"input_tokens": 60, "output_tokens": 120}}
cuerpo = json.dumps(ej, separators=(",", ":"))
r["json_resp_b"] = f"≈ {num(len(cuerpo) / 1000, 1)} kB"
r["json_texto_b"] = f"{len(texto60)} B"

# --- flujo SSE: lo que pesa un trozo de texto -------------------------
trozo = "hola "
ev = ("event: content_block_delta\ndata: " + json.dumps(
    {"type": "content_block_delta", "index": 0,
     "delta": {"type": "text_delta", "text": trozo}},
    separators=(",", ":")) + "\n\n")
r["sse_evento_b"] = f"{len(ev.encode())} B"
r["sse_texto_b"] = f"{len(trozo)} B"
r["sse_factor"] = f"≈ {num(len(ev.encode()) / len(trozo), 0)}"


# --- tokens de imagen --------------------------------------------------
for nombre, (w, h) in {"qvga": (320, 240), "vga": (640, 480),
                       "svga": (800, 600), "uxga": (1600, 1200)}.items():
    r[f"tok_{nombre}"] = f"{tokens_imagen(w, h)}"
r["base64_factor"] = f"{num(4 / 3, 2)}"
r["base64_pct"] = f"≈ {num(100 / 3, 0)} %"
jpeg_vga = 30_000                      # HIPÓTESIS: JPEG VGA calidad 12
r["jpeg_vga_hip"] = f"{num(jpeg_vga / 1000, 0)} kB"
r["jpeg_vga_b64"] = f"{num(jpeg_vga * 4 / 3 / 1000, 0)} kB"

# --- audio --------------------------------------------------------------
fs, seg = 16000, 3
wav = 44 + fs * seg * 2
r["wav_3s_b"] = f"{num(wav, 0)} B"
r["wav_3s_kib"] = f"≈ {num(wav / 1024, 0)} KiB"
r["wav_bitrate"] = f"{num(fs * 16 / 1000, 0)} kbit/s"
mbps = 2.0                             # HIPÓTESIS: caudal útil WiFi
r["wav_subida_ms"] = f"≈ {num(wav * 8 / (mbps * 1e6) * 1000, 0)} ms"
r["caudal_hip"] = f"{num(mbps, 0)} Mbit/s"
r["ganancia_desplaza_db"] = f"≈ {num(20 * math.log10(2 ** 3), 0)} dB"

# --- escenarios de coste (tokens: HIPÓTESIS) ---------------------------
for k, (e, s, n) in ESC.items():
    r[f"{k}_entrada"] = f"{e}"
    r[f"{k}_salida"] = f"{s}"
    r[f"{k}_dia"] = f"{n}"
    for mod, et in ((S, "s"), (H, "h")):
        c = precios.coste(mod, e, s)
        r[f"{k}_pet_{et}"] = dolares(c)
        r[f"{k}_mes_{et}"] = dolares(precios.coste_mensual(mod, e, s, n))
tot_s = sum(precios.coste_mensual(S, e, s, n) for e, s, n in ESC.values())
tot_h = sum(precios.coste_mensual(H, e, s, n) for e, s, n in ESC.values())
r["total_mes_s"] = dolares(tot_s)
r["total_mes_h"] = dolares(tot_h)
r["herr_def_hip"] = f"{HERR_DEF}"
r["herr_sistema"] = f"{precios.TOKENS_SISTEMA_HERRAMIENTAS[S]}"

# --- el presupuesto diario acota el gasto ------------------------------
tokens_dia = 50_000
peor = tokens_dia * t[S].salida / 1e6      # todo como salida (cara)
r["presu_tokens"] = f"{num(tokens_dia, 0)}"
r["presu_peor_dia"] = dolares(peor)
r["presu_peor_mes"] = dolares(peor * 30)
por_min, rafaga = 6, 3
r["cubo_max_hora"] = f"{rafaga + por_min * 60}"
r["cubo_espera_s"] = f"{num(60 / por_min, 0)} s"

# --- LED de 71f ---------------------------------------------------------
vf, rr = 2.0, 330                        # HIPÓTESIS: LED rojo, 2,0 V
r["led_ma"] = f"≈ {num((3.3 - vf) / rr * 1000, 1)} mA"

# --- ejercicios --------------------------------------------------------
# E3: imagen 1280 × 720
r["e_tok_720p"] = f"{tokens_imagen(1280, 720)}"
r["e_tok_4k"] = f"{tokens_imagen(3840, 2160)}"
# E5: cámara cada minuto con Sonnet
e, s, _ = ESC["camara"]
r["e_cam_min_mes_s"] = dolares(precios.coste_mensual(S, e, s, 1440))
r["e_cam_min_mes_h"] = dolares(precios.coste_mensual(H, e, s, 1440))
# E6: grabación de 5 s
r["e_wav_5s_b"] = f"{num(44 + fs * 5 * 2, 0)} B"
# E9: 100 placas con el pulsador
e, s, n = ESC["pulsador"]
r["e_100_mes_s"] = dolares(100 * precios.coste_mensual(S, e, s, n))
# E10: caché: 2000 tokens de sistema leídos de la caché frente a no
c_sin = precios.coste(S, 2000 + 60, 120)
c_con = precios.coste(S, 60, 120, cache_lectura=2000)
r["e_cache_sin"] = dolares(c_sin)
r["e_cache_con"] = dolares(c_con)
r["e_cache_ahorro"] = f"≈ {num((1 - c_con / c_sin) * 100, 0)} %"

# E1: ahorro de tokens VGA frente a 1280 × 720
r["e_ahorro_720p"] = f"{tokens_imagen(1280, 720) - tokens_imagen(640, 480)}"
# E4: conexiones TLS en 150 kB libres (hipótesis), solo por los búferes
libres = 150_000
r["e_libres_hip"] = f"{num(libres / 1000, 0)} kB"
r["e_conexiones"] = f"{libres // (2 * tls)}"
# E5: solo 20 fotos al día
e, s, _ = ESC["camara"]
r["e_cam_20_mes_s"] = dolares(precios.coste_mensual(S, e, s, 20))
r["e_cam_20_mes_h"] = dolares(precios.coste_mensual(H, e, s, 20))
# E9: tokens al día para no pasar de 0,10 $ diarios (todo salida)
r["e_tokens_010"] = f"{num(0.10 / t[S].salida * 1e6, 0)}"
r["e_100_mes_h"] = dolares(100 * precios.coste_mensual(H, *ESC["pulsador"]))

print(json.dumps(r, ensure_ascii=False))
