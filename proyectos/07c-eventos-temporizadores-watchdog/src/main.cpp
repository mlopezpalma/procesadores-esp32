// Capítulo 7 — Grupos de eventos, temporizadores software y watchdog.
// - Un temporizador software periódico (500 ms) conmuta el LED.
// - El pulsador (ISR) pone el bit PULSADO en un grupo de eventos y
//   arranca un temporizador de un solo disparo de 3 s.
// - Una tarea «sensor» pone el bit DATOS cada 2 s.
// - El «coordinador» espera a que estén los DOS bits y lo cuenta.
// - La tarea «vigilada» está apuntada al watchdog de tareas (TWDT).
//   Si escribes «b» en el monitor serie se cuelga a propósito y, a los
//   TIMEOUT_WDT_MS, el TWDT reinicia el chip.
#include <Arduino.h>
#include <esp_task_wdt.h>

#if CONFIG_IDF_TARGET_ESP32
constexpr uint8_t PIN_LED = 18;
constexpr uint8_t PIN_PULSADOR = 23;
#elif CONFIG_IDF_TARGET_ESP32C6
constexpr uint8_t PIN_LED = 18;
constexpr uint8_t PIN_PULSADOR = 21;
#elif CONFIG_IDF_TARGET_ESP32H2
constexpr uint8_t PIN_LED = 10;
constexpr uint8_t PIN_PULSADOR = 22;
#else  // ESP32-S2, ESP32-S3 y ESP32-C3
constexpr uint8_t PIN_LED = 4;
constexpr uint8_t PIN_PULSADOR = 7;
#endif

constexpr EventBits_t BIT_PULSADO = 1 << 0;
constexpr EventBits_t BIT_DATOS = 1 << 1;
constexpr uint32_t TIMEOUT_WDT_MS = 5000;

EventGroupHandle_t eventos;
TimerHandle_t latido, unSoloDisparo;
volatile bool colgarse = false;

void ARDUINO_ISR_ATTR alPulsar() {
  BaseType_t despertar = pdFALSE;
  xEventGroupSetBitsFromISR(eventos, BIT_PULSADO, &despertar);
  xTimerStartFromISR(unSoloDisparo, &despertar);  // (re)arranca 3 s
  portYIELD_FROM_ISR(despertar);  // cambia de tarea si hace falta
}

void alLatir(TimerHandle_t) {  // corre en la tarea de temporizadores
  digitalWrite(PIN_LED, !digitalRead(PIN_LED));
}

void alPasar3s(TimerHandle_t) {
  Serial.println("3 s sin pulsar desde la última pulsación");
}

void sensor(void *) {
  for (;;) {
    vTaskDelay(pdMS_TO_TICKS(2000));
    xEventGroupSetBits(eventos, BIT_DATOS);
  }
}

void coordinador(void *) {
  uint32_t veces = 0;
  for (;;) {
    // Espera a los dos bits (pdTRUE) y los borra al salir (pdTRUE).
    xEventGroupWaitBits(eventos, BIT_PULSADO | BIT_DATOS, pdTRUE,
                        pdTRUE, portMAX_DELAY);
    Serial.printf("pulsación + datos nuevos: %lu veces\n", ++veces);
  }
}

void vigilada(void *) {
  ESP_ERROR_CHECK(esp_task_wdt_add(nullptr));  // me apunto al TWDT
  for (;;) {
    if (colgarse) {
      Serial.println("vigilada: me cuelgo (espero algo que no llega)");
      vTaskDelay(portMAX_DELAY);           // ya no alimenta al perro
    }
    esp_task_wdt_reset();                  // «sigo viva»
    vTaskDelay(pdMS_TO_TICKS(1000));
  }
}

void setup() {
  Serial.begin(115200);
  delay(1500);
  if (esp_reset_reason() == ESP_RST_TASK_WDT) {
    Serial.println("El reinicio anterior lo provocó el TWDT");
  }
  pinMode(PIN_LED, OUTPUT);
  pinMode(PIN_PULSADOR, INPUT_PULLUP);

  esp_task_wdt_config_t cfg = {.timeout_ms = TIMEOUT_WDT_MS,
                               .idle_core_mask = 1,  // vigila IDLE0
                               .trigger_panic = true};
  if (esp_task_wdt_reconfigure(&cfg) != ESP_OK) {
    esp_task_wdt_init(&cfg);  // por si el núcleo no lo arrancó
  }

  eventos = xEventGroupCreate();
  latido = xTimerCreate("latido", pdMS_TO_TICKS(500), pdTRUE,
                        nullptr, alLatir);           // periódico
  unSoloDisparo = xTimerCreate("3s", pdMS_TO_TICKS(3000), pdFALSE,
                               nullptr, alPasar3s);  // una vez
  xTimerStart(latido, 0);
  attachInterrupt(PIN_PULSADOR, alPulsar, FALLING);

  xTaskCreate(sensor, "sensor", 2048, nullptr, 2, nullptr);
  xTaskCreate(coordinador, "coordinador", 3072, nullptr, 3, nullptr);
  xTaskCreate(vigilada, "vigilada", 3072, nullptr, 1, nullptr);
  Serial.println("Pulsa el botón; escribe b para colgar «vigilada»");
}

void loop() {
  if (Serial.available() && Serial.read() == 'b') colgarse = true;
  delay(20);
}
