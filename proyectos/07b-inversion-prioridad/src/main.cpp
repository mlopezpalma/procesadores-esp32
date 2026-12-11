// Capítulo 7 — Inversión de prioridad provocada a propósito.
// Tres tareas en el mismo núcleo comparten un recurso:
//  - BAJA (prioridad 1) lo toma y trabaja TRABAJO_BAJA_MS con él;
//  - ALTA (prioridad 3) lo pide poco después y queda bloqueada;
//  - MEDIA (prioridad 2) no usa el recurso, pero gasta CPU MEDIA_MS.
// Con un semáforo binario, MEDIA retrasa a BAJA y, por tanto, a ALTA.
// Con un mutex, BAJA hereda la prioridad 3 y MEDIA ya no se cuela.
// Un director (prioridad 4) repite la escena y mide la espera de ALTA.
#include <Arduino.h>

constexpr BaseType_t NUCLEO = 0;  // juntas: véase «Los dos núcleos»
constexpr uint32_t TRABAJO_BAJA_MS = 50;
constexpr uint32_t MEDIA_MS = 200;
constexpr uint32_t RETRASO_ALTA_MS = 10;  // ALTA llega con BAJA dentro

SemaphoreHandle_t recurso;               // semáforo o mutex
TaskHandle_t hBaja, hMedia, hAlta, hDirector;
volatile int64_t esperaAltaUs = 0;

// Gasta CPU de verdad durante ms milisegundos (no duerme).
void trabajar(uint32_t ms) {
  const int64_t fin = esp_timer_get_time() + 1000LL * ms;
  while (esp_timer_get_time() < fin) {
  }
}

void baja(void *) {
  for (;;) {
    ulTaskNotifyTake(pdTRUE, portMAX_DELAY);
    xSemaphoreTake(recurso, portMAX_DELAY);
    trabajar(TRABAJO_BAJA_MS);          // sección crítica larga
    xSemaphoreGive(recurso);
  }
}

void media(void *) {
  for (;;) {
    ulTaskNotifyTake(pdTRUE, portMAX_DELAY);
    trabajar(MEDIA_MS);                 // no toca el recurso
  }
}

void alta(void *) {
  for (;;) {
    ulTaskNotifyTake(pdTRUE, portMAX_DELAY);
    const int64_t t0 = esp_timer_get_time();
    xSemaphoreTake(recurso, portMAX_DELAY);
    esperaAltaUs = esp_timer_get_time() - t0;
    xSemaphoreGive(recurso);
    xTaskNotifyGive(hDirector);         // escena terminada
  }
}

// Una escena completa: BAJA entra, llega ALTA, se despierta MEDIA.
void escena(bool conMutex) {
  if (conMutex) {
    recurso = xSemaphoreCreateMutex();   // con herencia de prioridad
  } else {
    recurso = xSemaphoreCreateBinary();  // sin herencia
    xSemaphoreGive(recurso);             // el binario nace vacío
  }
  xTaskNotifyGive(hBaja);
  vTaskDelay(pdMS_TO_TICKS(RETRASO_ALTA_MS));
  xTaskNotifyGive(hAlta);
  xTaskNotifyGive(hMedia);
  if (ulTaskNotifyTake(pdTRUE, pdMS_TO_TICKS(2000)) == 0) {
    Serial.println("ALTA no terminó en 2 s");
  }
  Serial.printf("%-17s ALTA esperó %6.1f ms\n",
                conMutex ? "mutex:" : "semáforo binario:",
                esperaAltaUs / 1000.0);
  vTaskDelay(pdMS_TO_TICKS(MEDIA_MS + 100));  // que todas acaben
  vSemaphoreDelete(recurso);
}

void director(void *) {
  for (;;) {
    escena(false);
    escena(true);
    vTaskDelay(pdMS_TO_TICKS(2000));
  }
}

void crear(TaskFunction_t f, const char *nombre, UBaseType_t prio,
           TaskHandle_t *h) {
  xTaskCreatePinnedToCore(f, nombre, 3072, nullptr, prio, h, NUCLEO);
}

void setup() {
  Serial.begin(115200);
  delay(1500);
  crear(baja, "baja", 1, &hBaja);
  crear(media, "media", 2, &hMedia);
  crear(alta, "alta", 3, &hAlta);
  crear(director, "director", 4, &hDirector);
}

void loop() {
  vTaskDelete(nullptr);  // la tarea de loop() no se necesita
}
