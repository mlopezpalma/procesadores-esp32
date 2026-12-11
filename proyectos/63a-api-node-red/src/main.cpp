// 63a — El ESP32 como cliente de la API HTTP de un flujo de Node-RED
// (node-red/63-api-placas.json):
//   POST /api/medida       {"placa":…,"temp":…,"n":…,"rssi":…}
//                          cada 10 s; 204 si la acepta, 400 si no
//   GET  /api/orden/<id>   «ON» u «OFF» cada 5 s; 404 sin orden
// El LED (o el relé) obedece la orden. Sin broker ni bibliotecas:
// solo HTTPClient, que viene con el núcleo.
#include <Arduino.h>
#include <HTTPClient.h>
#include "red.h"
#if __has_include("secretos.h")
#include "secretos.h"
#else
#include "secretos.ejemplo.h"
#endif

#if CONFIG_IDF_TARGET_ESP32C3
constexpr int PIN_RELE = 7;     // LED con 330 Ω (o módulo de relé)
#else
constexpr int PIN_RELE = 18;
#endif
constexpr uint32_t PERIODO_MEDIDA_MS = 10000;
constexpr uint32_t PERIODO_ORDEN_MS = 5000;
constexpr uint16_t ESPERA_MAX_MS = 2000;  // tope de cada petición

String id;
uint32_t ultimaMedida = 0, ultimaOrden = 0, secuencia = 0;
uint32_t buenas = 0, malas = 0;

// POST de una medida. Devuelve el código HTTP (negativo: sin red).
int enviarMedida() {
  char cuerpo[96];
  snprintf(cuerpo, sizeof cuerpo,
           "{\"placa\":\"%s\",\"temp\":%.1f,\"n\":%lu,\"rssi\":%d}",
           id.c_str(), temperatureRead(),
           (unsigned long)++secuencia, WiFi.RSSI());
  HTTPClient http;
  http.setTimeout(ESPERA_MAX_MS);
  http.setConnectTimeout(ESPERA_MAX_MS);
  http.begin(String(NODERED_URL) + "/api/medida");
  http.addHeader("Content-Type", "application/json");
  int codigo = http.POST(cuerpo);
  if (codigo == 400) {             // el flujo dice qué no le gustó
    Serial.printf("rechazada: %s\n", http.getString().c_str());
  }
  http.end();
  return codigo;
}

// GET de la orden. Solo cambia el LED con «ON» u «OFF».
int pedirOrden() {
  HTTPClient http;
  http.setTimeout(ESPERA_MAX_MS);
  http.setConnectTimeout(ESPERA_MAX_MS);
  http.begin(String(NODERED_URL) + "/api/orden/" + id);
  int codigo = http.GET();
  if (codigo == 200) {
    String orden = http.getString();
    orden.trim();
    if (orden == "ON" || orden == "OFF") {
      bool encender = orden == "ON";
      if (digitalRead(PIN_RELE) != encender) {
        digitalWrite(PIN_RELE, encender);
        Serial.printf("orden: %s\n", orden.c_str());
      }
    }
  }
  http.end();
  return codigo;
}

void setup() {
  Serial.begin(115200);
  pinMode(PIN_RELE, OUTPUT);
  red::iniciar(WIFI_SSID, WIFI_CLAVE);
  id = red::idPlaca();
  Serial.printf("Placa %s; API en %s\n", id.c_str(), NODERED_URL);
  if (strlen(WIFI_SSID) == 0) {
    Serial.println("Falta la WiFi en include/secretos.h");
  }
}

void loop() {
  if (!red::mantener()) return;
  uint32_t ahora = millis();
  if (ahora - ultimaMedida >= PERIODO_MEDIDA_MS) {
    ultimaMedida = ahora;
    int codigo = enviarMedida();
    codigo == 204 ? buenas++ : malas++;
    Serial.printf("medida %lu: %d (bien %lu, mal %lu)\n",
                  (unsigned long)secuencia, codigo,
                  (unsigned long)buenas, (unsigned long)malas);
  }
  if (ahora - ultimaOrden >= PERIODO_ORDEN_MS) {
    ultimaOrden = ahora;
    pedirOrden();
  }
}
