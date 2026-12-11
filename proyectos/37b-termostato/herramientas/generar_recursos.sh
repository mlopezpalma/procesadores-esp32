#!/bin/sh
# Genera las fuentes con tildes y el icono del termostato.
# Necesita Node.js (npx), Python con numpy, pypng y lz4, y LVGL 9.6
# (LVGL=carpeta de lvgl, p. ej. .pio/libdeps/cyd/lvgl al compilar).
set -e
cd "$(dirname "$0")/.."
LVGL=${LVGL:-.pio/libdeps/cyd/lvgl}
TTF=${TTF:-/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf}
PY=${PY:-python3}
CONV="npx -y lv_font_conv@1.5.3"
# --no-compress: LVGL no dibuja fuentes comprimidas salvo que se
# active LV_USE_FONT_COMPRESSED en lv_conf.h
# 20 px: ASCII y Latin-1 (á é í ó ú ñ ü ¿ ¡ º °), 4 bits por píxel
$CONV --font "$TTF" --size 20 --bpp 4 -r 0x20-0x7E,0xA0-0xFF \
  --no-compress --format lvgl --lv-include lvgl.h \
  --lv-font-name fuente_20 -o src/recursos/fuente_20.c
# 48 px: solo los símbolos de la temperatura
$CONV --font "$TTF" --size 48 --bpp 4 --symbols "0123456789,.-−°C " \
  --no-compress --format lvgl --lv-include lvgl.h \
  --lv-font-name fuente_48 -o src/recursos/fuente_48.c
# Icono: PNG con transparencia → matriz C en RGB565A8
PNG="${TMPDIR:-/tmp}/icono_llama.png"
"$PY" herramientas/icono_llama.py "$PNG"
"$PY" "$LVGL/scripts/LVGLImage.py" --ofmt C --cf RGB565A8 \
  -o src/recursos --name icono_llama "$PNG"
