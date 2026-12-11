// Distancia por FTM (802.11mc): una placa es respondedor (punto de
// acceso con FTM) y otra iniciadora (estación que mide el tiempo de
// ida y vuelta). Mantén BOOT pulsado al arrancar para ser respondedor.
// Variantes con FTM en 3.3.13: S2, S3, C3 y C6 (no el ESP32 clásico).
#include <Arduino.h>
#include <WiFi.h>

#if CONFIG_IDF_TARGET_ESP32C3 || CONFIG_IDF_TARGET_ESP32C6
constexpr int PIN_BOOT = 9;
#else
constexpr int PIN_BOOT = 0;
#endif
#if __has_include("secretos.h")
#include "secretos.h"                // SSID_FTM y CLAVE_FTM
#else
#include "secretos.ejemplo.h"
#endif
constexpr uint8_t TRAMAS = 32;       // 16, 24, 32 o 64 por sesión
constexpr uint16_t PERIODO_RAFAGA = 2;  // en unidades de 100 ms
constexpr int MEDIDAS = 20;          // medidas para la estadística

SemaphoreHandle_t hayInforme;
volatile bool exito = false;
volatile uint32_t distanciaCm = 0, rttNs = 0;

void alInforme(arduino_event_t* ev) {
  wifi_event_ftm_report_t* r = &ev->event_info.wifi_ftm_report;
  exito = r->status == FTM_STATUS_SUCCESS;
  if (exito) {
    distanciaCm = r->dist_est;       // centímetros
    rttNs = r->rtt_est;              // nanosegundos
    free(r->ftm_report_data);        // lo reserva el driver
  }
  xSemaphoreGive(hayInforme);
}

void iniciador() {
  hayInforme = xSemaphoreCreateBinary();
  WiFi.onEvent(alInforme, ARDUINO_EVENT_WIFI_FTM_REPORT);
  WiFi.begin(SSID_FTM, CLAVE_FTM);
  while (!WiFi.isConnected()) delay(100);   // solo en el arranque
  Serial.println("conectada al respondedor; midiendo");
}

void respondedor() {
  // último argumento true: el AP responde a las peticiones FTM
  WiFi.softAP(SSID_FTM, CLAVE_FTM, 1, 0, 4, true);
  Serial.println("respondedor FTM en el canal 1");
}

void setup() {
  Serial.begin(115200);
  delay(1000);
  pinMode(PIN_BOOT, INPUT_PULLUP);
  if (digitalRead(PIN_BOOT) == LOW) respondedor(); else iniciador();
}

void loop() {
  if (WiFi.getMode() == WIFI_AP) return;   // el respondedor no hace más
  float suma = 0, suma2 = 0;
  int validas = 0;
  for (int i = 0; i < MEDIDAS; i++) {
    if (!WiFi.initiateFTM(TRAMAS, PERIODO_RAFAGA)) continue;
    if (xSemaphoreTake(hayInforme, pdMS_TO_TICKS(5000)) != pdTRUE) {
      continue;
    }
    if (!exito) continue;
    float d = distanciaCm / 100.0f;
    suma += d;
    suma2 += d * d;
    validas++;
  }
  if (validas > 1) {
    float media = suma / validas;
    float var = (suma2 - validas * media * media) / (validas - 1);
    Serial.printf("d = %.2f m  desv. %.2f m  n = %d  RTT %lu ns\n",
                  media, sqrtf(fmaxf(var, 0)), validas, rttNs);
  } else {
    Serial.println("sin medidas válidas");
  }
}
