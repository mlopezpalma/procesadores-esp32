// Capítulo 37 — Panel de sensores con gráficas en vivo y los dos
// núcleos: los sensores (simulados) y su filtrado en el núcleo 0;
// LVGL, solo, en el núcleo 1 (el de loop). Se comunican por una
// cola, nunca llamando a LVGL desde el otro núcleo.
#include <Arduino.h>
#include "lv_puerto.h"
#include "ui_panel.h"

constexpr uint32_t PERIODO_MS = 100;     // 10 muestras por segundo
QueueHandle_t cola;

// Núcleo 0: «lee» tres sensores y los suaviza (media móvil de 8)
void tareaSensores(void*) {
  float t = 0, filtro[3][8] = {};
  uint32_t k = 0;
  TickType_t marca = xTaskGetTickCount();
  for (;;) {
    t += PERIODO_MS / 1000.0f;
    const float bruto[3] = {
        22 + 3 * sinf(t / 20) + random(-50, 50) / 100.0f,   // °C
        45 + 10 * sinf(t / 33) + random(-200, 200) / 100.0f, // %
        1013 + 4 * sinf(t / 60)};                            // hPa
    Muestra m;
    for (int i = 0; i < 3; i++) {
      filtro[i][k % 8] = bruto[i];
      float s = 0;
      for (float v : filtro[i]) s += v;
      m.v[i] = k < 8 ? bruto[i] : s / 8;
    }
    m.ms = millis();
    k++;
    xQueueSend(cola, &m, 0);            // si está llena, se pierde
    vTaskDelayUntil(&marca, pdMS_TO_TICKS(PERIODO_MS));
  }
}

void setup() {
  Serial.begin(115200);
  cola = xQueueCreate(32, sizeof(Muestra));
  lvPuertoIniciar();
  uiPanelCrear(cola);
  xTaskCreatePinnedToCore(tareaSensores, "sensores", 4096, nullptr,
                          2, nullptr, 0);   // núcleo 0
}

// Núcleo 1: LVGL. Se mide cuánto tiempo pasa dentro de
// lv_timer_handler (dibujar + volcar) en cada segundo.
void loop() {
  static uint32_t tSeg = millis(), usLvgl = 0;
  const uint32_t t0 = micros();
  const uint32_t espera = lv_timer_handler();
  usLvgl += micros() - t0;
  if (millis() - tSeg >= 1000) {
    tSeg += 1000;
    const LvEstadisticas e = lvPuertoLeerYBorrar();
    const float cpu = usLvgl / 10000.0f;   // % de 1 s
    uiPanelRendimiento(cpu, e.volcados);
    Serial.printf("núcleo %d  LVGL %.1f %%  volcados %lu  px %lu\n",
                  xPortGetCoreID(), cpu, e.volcados, e.pixeles);
    usLvgl = 0;
  }
  delay(espera < 5 ? espera : 5);
}
