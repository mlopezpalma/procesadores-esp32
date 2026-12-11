// Pantalla del osciloscopio: traza, nivel de disparo y base de
// tiempo. Solo se llama desde la tarea de LVGL (núcleo 1).
#pragma once
#include <Arduino.h>

constexpr int PUNTOS = 300;      // puntos de la traza en pantalla

struct Traza {
  uint16_t y[PUNTOS];            // cuentas del ADC, 0–4095
  float hz;                      // frecuencia medida
  float usPorPunto;              // tiempo entre puntos
  bool disparada;
};

void uiOsciloscopioCrear(QueueHandle_t cola, volatile int* nivel,
                         volatile int* diezmado);
