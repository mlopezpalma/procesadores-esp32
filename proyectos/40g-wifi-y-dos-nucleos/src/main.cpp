// WiFi en el núcleo 0 y la aplicación en el 1. Un lazo de control a
// 1 kHz mide su propio jitter mientras otra tarea satura la radio con
// datagramas UDP. Primero corre en el núcleo 0 (el del WiFi y lwIP en
// el sdkconfig de 3.3.13) y después en el 1. Solo ESP32 y S3.
#include <Arduino.h>
#include <WiFi.h>
#include <WiFiUdp.h>
#include <esp_timer.h>
#if __has_include("secretos.h")
#include "secretos.h"
#else
#include "secretos.ejemplo.h"
#endif

constexpr uint32_t PERIODO_US = 1000;     // lazo de control a 1 kHz
constexpr uint32_t FASE_MS = 20000;       // duración de cada fase
constexpr size_t DATAGRAMA = 1400;        // bytes por datagrama
constexpr int PRIORIDAD_CONTROL = 5;      // menor que lwIP (18) y WiFi

volatile int64_t peorDesvio = 0;          // µs
volatile uint32_t vueltas = 0;
volatile uint32_t enviados = 0;
TaskHandle_t tareaControl = nullptr;

void control(void*) {
  TickType_t marca = xTaskGetTickCount();
  int64_t anterior = esp_timer_get_time();
  for (;;) {
    vTaskDelayUntil(&marca, pdMS_TO_TICKS(1));  // tick de 1 ms
    int64_t ahora = esp_timer_get_time();
    int64_t desvio = llabs(ahora - anterior - (int64_t)PERIODO_US);
    if (desvio > peorDesvio) peorDesvio = desvio;
    anterior = ahora;
    volatile float x = 0;                      // «cálculo» del lazo
    for (int i = 0; i < 200; i++) x += i * 0.5f;
    vueltas++;
  }
}

void cargaRed(void*) {
  WiFiUDP udp;
  static uint8_t carga[DATAGRAMA];
  for (;;) {
    if (WiFi.isConnected()) {
      udp.beginPacket(WiFi.gatewayIP(), 9);   // puerto «discard»
      udp.write(carga, DATAGRAMA);
      if (udp.endPacket()) enviados++;
    }
    vTaskDelay(1);                            // cede la CPU
  }
}

void fase(int nucleo) {
  if (tareaControl) vTaskDelete(tareaControl);
  peorDesvio = 0;
  vueltas = 0;
  enviados = 0;
  xTaskCreatePinnedToCore(control, "control", 4096, nullptr,
                          PRIORIDAD_CONTROL, &tareaControl, nucleo);
  uint32_t t0 = millis();
  while (millis() - t0 < FASE_MS) delay(100);
  float s = FASE_MS / 1000.0f;
  Serial.printf("control en núcleo %d: %.0f vueltas/s, peor desvío "
                "%lld µs, %.0f datagramas/s\n", nucleo, vueltas / s,
                (long long)peorDesvio, enviados / s);
}

void setup() {
  Serial.begin(115200);
  delay(1000);
  WiFi.mode(WIFI_STA);
  WiFi.setSleep(false);
  WiFi.begin(WIFI_SSID, WIFI_CLAVE);
  uint32_t t0 = millis();
  while (!WiFi.isConnected() && millis() - t0 < 20000) delay(100);
  Serial.printf("WiFi %s; carga de red en el núcleo 0\n",
                WiFi.isConnected() ? "conectado" : "SIN conexión");
  xTaskCreatePinnedToCore(cargaRed, "carga", 4096, nullptr, 3,
                          nullptr, 0);
}

void loop() {
  fase(0);   // control junto al WiFi
  fase(1);   // control en el otro núcleo
}
