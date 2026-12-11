// Puerto de LVGL 9 para un ILI9341 de 320 × 240 por SPI con DMA
// (LovyanGFX) y táctil XPT2046 calibrado (capítulo 36).
#pragma once
#include <lvgl.h>

constexpr int LV_ANCHO = 320, LV_ALTO = 240;

struct LvEstadisticas {
  uint32_t volcados;      // llamadas a flush_cb
  uint32_t pixeles;       // píxeles enviados por SPI
  uint32_t usVolcado;     // µs dentro de flush_cb
};

void lvPuertoIniciar();
LvEstadisticas lvPuertoLeerYBorrar();
