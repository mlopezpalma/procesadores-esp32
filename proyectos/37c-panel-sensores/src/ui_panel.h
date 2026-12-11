// Panel de sensores: pestañas con gráfica, medidor, resumen en
// rejilla y tabla. Solo se llama desde la tarea de LVGL.
#pragma once
#include <Arduino.h>

struct Muestra {
  float v[3];          // temperatura, humedad, presión
  uint32_t ms;
};

void uiPanelCrear(QueueHandle_t cola);
void uiPanelRendimiento(float cpuLvgl, uint32_t volcados);
