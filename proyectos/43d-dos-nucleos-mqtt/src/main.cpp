// Capítulo 43, proyecto 43d: MQTT en un núcleo, adquisición en el otro.
// Un temporizador esp_timer despierta cada 1 ms a la tarea de
// adquisición (núcleo 1), que lee el ADC y anota cuánto se ha
// retrasado. Cada 1000 muestras manda un resumen por una cola a la
// tarea de red, y el cliente MQTT (con su tarea en el núcleo 0)
// lo publica. En C3 y C6 todo comparte el único núcleo.
#include <Arduino.h>
#include <WiFi.h>
#include <espMqttClient.h>
#include "esp_timer.h"
#if __has_include("secretos.h")
#include "secretos.h"
#else
#include "secretos.ejemplo.h"
#endif
#include "red.h"

#if CONFIG_IDF_TARGET_ESP32
constexpr int PIN_ADC = 34;               // ADC1, solo entrada
#elif CONFIG_IDF_TARGET_ESP32S3
constexpr int PIN_ADC = 1;                // ADC1_CH0
#else
constexpr int PIN_ADC = 0;                // ADC1_CH0 en C3 y C6
#endif
#if CONFIG_FREERTOS_NUMBER_OF_CORES == 1
constexpr int NUCLEO_RED = 0, NUCLEO_ADQ = 0;
#else
constexpr int NUCLEO_RED = 0, NUCLEO_ADQ = 1;
#endif
constexpr uint32_t PERIODO_US = 1000;     // 1 kHz
constexpr uint32_t BLOQUE = 1000;         // un resumen por segundo

struct Resumen {
  uint32_t bloque;
  float media;                            // cuentas del ADC
  uint32_t retrasoMaxUs;                  // peor despertar tardío
  uint32_t perdidas;                      // periodos saltados
};

// Cliente con su tarea en NUCLEO_RED, prioridad 1.
espMqttClient mqtt(1, NUCLEO_RED);
QueueHandle_t colaResumen;
TaskHandle_t tareaAdq;
volatile bool conectado = false;
String tema;
uint32_t ultimoIntento = 0;

void alTic(void*) {                       // corre en la tarea esp_timer
  xTaskNotifyGive(tareaAdq);
}

void adquirir(void*) {
  int64_t previsto = esp_timer_get_time() + PERIODO_US;
  Resumen r = {};
  uint64_t suma = 0;
  uint32_t n = 0;
  for (;;) {
    ulTaskNotifyTake(pdTRUE, portMAX_DELAY);
    int64_t ahora = esp_timer_get_time();
    int64_t retraso = ahora - previsto;
    while (retraso >= PERIODO_US) {       // se saltó algún periodo
      r.perdidas++;
      previsto += PERIODO_US;
      retraso -= PERIODO_US;
    }
    previsto += PERIODO_US;
    if (retraso > (int64_t)r.retrasoMaxUs) {
      r.retrasoMaxUs = retraso;
    }
    suma += analogRead(PIN_ADC);
    if (++n == BLOQUE) {
      r.media = float(suma) / n;
      xQueueSend(colaResumen, &r, 0);     // si está llena, se pierde
      r.bloque++;
      r.retrasoMaxUs = 0;
      r.perdidas = 0;
      suma = 0;
      n = 0;
    }
  }
}

void setup() {
  Serial.begin(115200);
  colaResumen = xQueueCreate(8, sizeof(Resumen));
  red::iniciar(WIFI_SSID, WIFI_CLAVE);
  tema = "libro/" + red::idPlaca() + "/adquisicion";
  static String id = "adq-" + red::idPlaca();
  mqtt.setServer(MQTT_HOST, MQTT_PUERTO)
      .setClientId(id.c_str())
      .onConnect([](bool) { conectado = true; })
      .onDisconnect([](espMqttClientTypes::DisconnectReason) {
        conectado = false;
      });
  if (strlen(MQTT_USUARIO) > 0) {
    mqtt.setCredentials(MQTT_USUARIO, MQTT_CLAVE);
  }
  // Adquisición con prioridad alta, fijada a su núcleo.
  xTaskCreatePinnedToCore(adquirir, "adq", 4096, nullptr, 10,
                          &tareaAdq, NUCLEO_ADQ);
  esp_timer_create_args_t args = {};
  args.callback = alTic;
  args.name = "tic";
  esp_timer_handle_t tic;
  esp_timer_create(&args, &tic);
  esp_timer_start_periodic(tic, PERIODO_US);
  Serial.printf("Red en núcleo %d, adquisición en núcleo %d\n",
                NUCLEO_RED, NUCLEO_ADQ);
}

void loop() {                             // loop() corre en el núcleo 1
  bool wifi = red::mantener();
  if (wifi && !conectado && millis() - ultimoIntento > 5000) {
    ultimoIntento = millis();
    mqtt.connect();
  }
  Resumen r;
  if (xQueueReceive(colaResumen, &r, pdMS_TO_TICKS(100))) {
    char c[96];
    snprintf(c, sizeof c,
             "{\"b\":%lu,\"media\":%.1f,\"retraso_max_us\":%lu,"
             "\"perdidas\":%lu}",
             (unsigned long)r.bloque, r.media,
             (unsigned long)r.retrasoMaxUs, (unsigned long)r.perdidas);
    Serial.println(c);
    if (conectado) {
      mqtt.publish(tema.c_str(), 0, false, c);
    }
  }
}
