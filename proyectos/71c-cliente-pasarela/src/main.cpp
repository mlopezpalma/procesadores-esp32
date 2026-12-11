// Capítulo 71c — Cliente de la pasarela: al pulsar el botón, la placa
// manda la pregunta a la pasarela del PC (python/llm/pasarela.py) y
// escribe la respuesta según llega, en flujo SSE. La placa no tiene
// la clave de la API, solo su token de dispositivo. Respeta el 429 de
// la pasarela: no vuelve a preguntar hasta que pase Retry-After.
// La pregunta se cambia escribiendo otra en el monitor serie.
#include <Arduino.h>
#include <ArduinoJson.h>
#include <WiFi.h>
#include <llm_libro.h>
#if __has_include("secretos.h")
#include "secretos.h"
#else
#include "secretos.ejemplo.h"
#endif

// Pulsador a GND con pull-up interno; ninguno es pin de arranque.
#if CONFIG_IDF_TARGET_ESP32
constexpr int PIN_BOTON = 27;
#elif CONFIG_IDF_TARGET_ESP32C6
constexpr int PIN_BOTON = 2;
#else  // S2, S3 y C3
constexpr int PIN_BOTON = 4;
#endif
constexpr uint32_t ANTIRREBOTE_MS = 50;

String pregunta = "Dime un consejo corto para soldar componentes SMD.";
sse::LectorSse<512> lector;
uint32_t esperar_hasta = 0;  // millis() hasta el que no se pregunta

// Petición POST /v1/preguntar?flujo=1 y lectura de los eventos.
void preguntar() {
  WiFiClient red;
  red.setTimeout(30);  // s, para readStringUntil
  if (!red.connect(PASARELA_HOST, PASARELA_PUERTO)) {
    Serial.println("La pasarela no contesta");
    return;
  }
  JsonDocument d;
  d["texto"] = pregunta;
  String c;
  serializeJson(d, c);
  red.printf("POST /v1/preguntar?flujo=1 HTTP/1.1\r\nHost: %s\r\n"
             "Authorization: Bearer %s\r\n"
             "Content-Type: application/json\r\n"
             "Content-Length: %u\r\nConnection: close\r\n\r\n",
             PASARELA_HOST, DISPOSITIVO_TOKEN, c.length());
  red.print(c);
  int codigo = red.readStringUntil('\n').substring(9, 12).toInt();
  uint32_t reintento = 0;
  for (String l; red.connected() || red.available();) {
    l = red.readStringUntil('\n');
    l.trim();
    if (l.isEmpty()) break;
    if (l.startsWith("Retry-After:"))
      reintento = l.substring(12).toInt();
  }
  if (codigo == 429) {
    esperar_hasta = millis() + reintento * 1000;
    Serial.printf("Límite de la pasarela: espera %lu s\n",
                  (unsigned long)reintento);
  }
  if (codigo != 200) {
    Serial.printf("HTTP %d: %s\n", codigo,
                  red.readString().c_str());  // {"error": ...}
    return;
  }
  lector.siguiente();
  while (red.connected() || red.available()) {
    int b = red.read();
    if (b < 0) {
      delay(1);
      continue;
    }
    if (!lector.meter(char(b))) continue;
    JsonDocument ev;
    if (!deserializeJson(ev, lector.datos())) {
      if (!strcmp(lector.evento(), "fin")) {
        Serial.printf("\n[%d + %d tokens · %.5f $]\n",
                      ev["entrada"] | 0, ev["salida"] | 0,
                      ev["coste_usd"] | 0.0);
      } else {
        Serial.print(ev["t"].as<const char*>());
      }
    }
    lector.siguiente();
  }
}

void setup() {
  Serial.begin(115200);
  pinMode(PIN_BOTON, INPUT_PULLUP);
  WiFi.mode(WIFI_STA);
  if (strlen(WIFI_SSID) == 0) {
    Serial.println("Rellena include/secretos.h");
    return;
  }
  WiFi.begin(WIFI_SSID, WIFI_CLAVE);
  Serial.printf("Pulsa el botón (GPIO%d) para preguntar\n", PIN_BOTON);
}

void loop() {
  static bool antes = true;
  static uint32_t cambio = 0;
  bool ahora = digitalRead(PIN_BOTON);
  if (ahora != antes && millis() - cambio > ANTIRREBOTE_MS) {
    cambio = millis();
    antes = ahora;
    bool puede = (int32_t)(millis() - esperar_hasta) >= 0;
    if (!ahora && WiFi.status() == WL_CONNECTED && puede) preguntar();
  }
  if (Serial.available()) {  // nueva pregunta por el monitor
    String p = Serial.readStringUntil('\n');
    p.trim();
    if (p.length()) {
      pregunta = p;
      Serial.printf("Pregunta: %s\n", pregunta.c_str());
    }
  }
}
