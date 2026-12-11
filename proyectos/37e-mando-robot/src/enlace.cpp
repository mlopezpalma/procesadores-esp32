// Robot simulado en el núcleo 0: integra la orden a 50 Hz y
// devuelve la pose. Si deja de recibir órdenes 500 ms, se para:
// es lo mismo que debe hacer el robot real si se pierde el enlace.
#include "enlace.h"

static QueueHandle_t colaOrden, colaPose;
constexpr float DT = 0.02f;            // 50 Hz
constexpr uint32_t PERRO_MS = 500;     // vigilancia del enlace

static void tareaRobot(void*) {
  Orden o = {0, 0};
  Pose p = {0, 0, 0};
  uint32_t ultima = 0;
  TickType_t marca = xTaskGetTickCount();
  for (;;) {
    if (xQueueReceive(colaOrden, &o, 0) == pdTRUE) ultima = millis();
    if (millis() - ultima > PERRO_MS) o = {0, 0};
    p.x += o.v * cosf(p.theta) * DT;   // uniciclo
    p.y += o.v * sinf(p.theta) * DT;
    p.theta += o.w * DT;
    xQueueOverwrite(colaPose, &p);
    vTaskDelayUntil(&marca, pdMS_TO_TICKS(20));
  }
}

void enlaceIniciar() {
  colaOrden = xQueueCreate(1, sizeof(Orden));
  colaPose = xQueueCreate(1, sizeof(Pose));
  xTaskCreatePinnedToCore(tareaRobot, "robot", 3072, nullptr, 2,
                          nullptr, 0);
}

void enlaceEnviar(const Orden& o) {
  Serial.printf("V,%.2f,%.2f\n", o.v, o.w);  // la trama del enlace
  xQueueOverwrite(colaOrden, &o);
}

bool enlaceRecibir(Pose& p) {
  return xQueueReceive(colaPose, &p, 0) == pdTRUE;
}
