// Capítulo 7 — Tareas y colas de FreeRTOS.
// Un productor genera una «medida» cada 10 ms y la manda por una cola.
// Un consumidor las recoge y calcula la media de cada bloque de 100.
// Un vigilante imprime cada 2 s cuántos mensajes esperan en la cola y
// cuánta pila le ha sobrado a cada tarea (uxTaskGetStackHighWaterMark).
#include <Arduino.h>

struct Medida {          // lo que viaja por la cola (se copia entero)
  uint32_t numero;
  int64_t instanteUs;
  float valor;
};

constexpr int LONGITUD_COLA = 20;     // mensajes
constexpr uint32_t PILA_PRODUCTOR = 2048;  // bytes en ESP-IDF
constexpr uint32_t PILA_CONSUMIDOR = 3072;
constexpr uint32_t PILA_VIGILANTE = 3072;

QueueHandle_t cola;
TaskHandle_t hProductor, hConsumidor, hVigilante;
volatile uint32_t perdidas = 0;  // mensajes que no cupieron

void productor(void *) {
  uint32_t n = 0;
  TickType_t ultimo = xTaskGetTickCount();
  for (;;) {
    Medida m = {n++, esp_timer_get_time(),
                20.0f + (esp_random() % 1000) / 1000.0f};
    if (xQueueSend(cola, &m, 0) != pdPASS) perdidas++;  // sin esperar
    vTaskDelayUntil(&ultimo, pdMS_TO_TICKS(10));  // periodo exacto
  }
}

void consumidor(void *) {
  Medida m;
  float suma = 0;
  int cuenta = 0;
  for (;;) {
    if (xQueueReceive(cola, &m, portMAX_DELAY) == pdPASS) {  // duerme
      suma += m.valor;
      if (++cuenta == 100) {
        Serial.printf("bloque hasta n=%lu: media %.3f\n",
                      m.numero, suma / cuenta);
        suma = 0;
        cuenta = 0;
      }
    }
  }
}

void vigilante(void *) {
  for (;;) {
    vTaskDelay(pdMS_TO_TICKS(2000));
    Serial.printf("cola %u/%d  perdidas %lu  | pila libre (bytes): "
                  "prod %u  cons %u  vig %u\n",
                  uxQueueMessagesWaiting(cola), LONGITUD_COLA, perdidas,
                  uxTaskGetStackHighWaterMark(hProductor),
                  uxTaskGetStackHighWaterMark(hConsumidor),
                  uxTaskGetStackHighWaterMark(nullptr));  // ella misma
  }
}

void setup() {
  Serial.begin(115200);
  delay(1500);
  cola = xQueueCreate(LONGITUD_COLA, sizeof(Medida));
  // Prioridad mayor = más urgente. El productor manda: prioridad 3.
  xTaskCreate(productor, "productor", PILA_PRODUCTOR, nullptr, 3,
              &hProductor);
  xTaskCreate(consumidor, "consumidor", PILA_CONSUMIDOR, nullptr, 2,
              &hConsumidor);
  xTaskCreate(vigilante, "vigilante", PILA_VIGILANTE, nullptr, 1,
              &hVigilante);
}

void loop() {
  vTaskDelete(nullptr);  // loop() no hace falta: se borra su tarea
}
