// Carga de red del caso 10 (la misma del caso 2, 08b). Una tarea
// fijada al núcleo 0 envía datagramas UDP de 1 KB si hay credenciales
// en secretos.h; si no, encadena escaneos WiFi. Las dos cosas hacen
// trabajar a la pila WiFi y a lwIP, que también viven en el núcleo 0.
#pragma once
#include <WiFi.h>
#include <WiFiUdp.h>
#if __has_include("secretos.h")
#include "secretos.h"
#else
#include "secretos.ejemplo.h"
#endif

namespace carga {

volatile bool activa = false;     // la tarea solo trabaja si es true
volatile uint32_t paquetes = 0;   // datagramas enviados
volatile uint32_t escaneos = 0;   // escaneos lanzados

static bool hayCredenciales() { return strlen(WIFI_SSID) > 0; }

static void tarea(void*) {
  static uint8_t datos[1024];
  WiFiUDP udp;
  for (;;) {
    if (!activa) {
      vTaskDelay(pdMS_TO_TICKS(10));
      continue;
    }
    if (WiFi.status() == WL_CONNECTED) {
      udp.beginPacket(DESTINO_UDP, PUERTO_UDP);
      udp.write(datos, sizeof datos);
      udp.endPacket();
      paquetes = paquetes + 1;
      vTaskDelay(1);  // ≈ 1000 datagramas por segundo como máximo
    } else {
      if (WiFi.scanComplete() != WIFI_SCAN_RUNNING) {
        WiFi.scanDelete();
        WiFi.scanNetworks(true);  // asíncrono: no bloquea
        escaneos = escaneos + 1;
      }
      vTaskDelay(pdMS_TO_TICKS(5));
    }
  }
}

// Arranca el WiFi y la tarea de carga, fijada al núcleo 0.
static void iniciar() {
  WiFi.mode(WIFI_STA);
  if (hayCredenciales()) {
    WiFi.begin(WIFI_SSID, WIFI_CLAVE);
    for (int i = 0; i < 100 && WiFi.status() != WL_CONNECTED; i++) {
      delay(100);  // hasta 10 s para conectar
    }
  }
  xTaskCreatePinnedToCore(tarea, "carga", 4096, nullptr, 5, nullptr, 0);
}

}  // namespace carga
