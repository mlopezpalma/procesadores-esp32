// Capítulo 46k — Dos núcleos con BLE. La pila Bluetooth (controlador
// y NimBLE) corre en el núcleo 0, como manda el sdkconfig del núcleo
// 3.3.13. Una tarea de adquisición toma una muestra del ADC cada 1 ms
// y junta 100 en una notificación (10 por segundo). Con la orden
// 'n0' o 'n1' la tarea se mueve de núcleo y se ve el efecto en la
// fluctuación (jitter) del muestreo, que se imprime cada segundo.
#include <Arduino.h>
#include <NimBLEDevice.h>

#if CONFIG_IDF_TARGET_ESP32
constexpr int PIN_ADC = 34;  // ADC1: funciona con la radio activa
#else
constexpr int PIN_ADC = 1;   // ESP32-S3, ADC1_CH0
#endif

#define UUID_SERVICIO "e0e50001-3478-44b5-bdd8-4504c75dd66f"
#define UUID_MUESTRAS "e0e50006-3478-44b5-bdd8-4504c75dd66f"

constexpr size_t POR_BLOQUE = 100;  // 100 muestras x 2 B = 200 B
struct Bloque {
  uint16_t muestra[POR_BLOQUE];
};

QueueHandle_t cola;
TaskHandle_t tareaAdq = nullptr;
NimBLECharacteristic* carMuestras = nullptr;
// Estadística del último segundo (la escribe la tarea, la lee loop).
volatile int32_t peorUs = 0;
volatile uint32_t tarde = 0;  // muestras con más de 100 µs de error

// Muestrea a 1 kHz con vTaskDelayUntil (tic de FreeRTOS = 1 ms).
void adquirir(void*) {
  Bloque b;
  size_t n = 0;
  TickType_t despertar = xTaskGetTickCount();
  int64_t anterior = esp_timer_get_time();
  for (;;) {
    vTaskDelayUntil(&despertar, pdMS_TO_TICKS(1));
    const int64_t ahora = esp_timer_get_time();
    const int32_t error = int32_t(ahora - anterior) - 1000;
    anterior = ahora;
    if (abs(error) > peorUs) peorUs = abs(error);
    if (abs(error) > 100) tarde = tarde + 1;
    b.muestra[n++] = analogRead(PIN_ADC);
    if (n == POR_BLOQUE) {
      xQueueSend(cola, &b, 0);  // si la cola está llena, se pierde
      n = 0;
    }
  }
}

void lanzarEn(BaseType_t nucleo) {
  if (tareaAdq) vTaskDelete(tareaAdq);
  // Prioridad 5: por encima de loop() (1), por debajo de la radio.
  xTaskCreatePinnedToCore(adquirir, "adq", 4096, nullptr, 5,
                          &tareaAdq, nucleo);
  Serial.printf("Adquisición en el núcleo %d; BLE en el núcleo %d\n",
                nucleo, CONFIG_BT_NIMBLE_PINNED_TO_CORE);
}

void setup() {
  Serial.begin(115200);
  analogReadResolution(12);
  cola = xQueueCreate(4, sizeof(Bloque));
  NimBLEDevice::init("Fabrica-46k");
  NimBLEDevice::setMTU(247);  // un bloque de 200 B en una notificación
  NimBLEServer* s = NimBLEDevice::createServer();
  s->advertiseOnDisconnect(true);
  carMuestras = s->createService(UUID_SERVICIO)
                    ->createCharacteristic(UUID_MUESTRAS,
                                           NIMBLE_PROPERTY::NOTIFY);
  NimBLEAdvertising* a = NimBLEDevice::getAdvertising();
  a->addServiceUUID(UUID_SERVICIO);
  a->enableScanResponse(true);
  a->setName("Fabrica-46k");
  a->start();
  lanzarEn(1);
}

uint32_t ultimo = 0;
String orden;

void loop() {
  Bloque b;
  if (xQueueReceive(cola, &b, pdMS_TO_TICKS(10)) == pdTRUE &&
      NimBLEDevice::getServer()->getConnectedCount() > 0) {
    carMuestras->notify(reinterpret_cast<uint8_t*>(&b), sizeof b);
  }
  if (millis() - ultimo >= 1000) {
    ultimo = millis();
    Serial.printf("núcleo %d: peor error %ld µs, %lu muestras tarde\n",
                  xTaskGetCoreID(tareaAdq), (long)peorUs,
                  (unsigned long)tarde);
    peorUs = 0;
    tarde = 0;
  }
  while (Serial.available()) {
    const char c = Serial.read();
    if (c != '\n') { orden += c; continue; }
    orden.trim();
    if (orden == "n0") lanzarEn(0);
    if (orden == "n1") lanzarEn(1);
    orden = "";
  }
}
