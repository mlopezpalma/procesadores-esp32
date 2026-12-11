// Solución del ejercicio 41.11: el servidor del proyecto 41b añade
// GET /api/historial con el RSSI de los últimos 60 s (un dato por
// segundo en un búfer circular). Las páginas son las de 41b.
#include <Arduino.h>
#include <WiFi.h>
#include <ESPmDNS.h>
#include <LittleFS.h>
#include <ESPAsyncWebServer.h>
#include <AsyncJson.h>
#include <ArduinoJson.h>
#if __has_include("secretos.h")
#include "secretos.h"
#else
#include "secretos.ejemplo.h"
#endif

constexpr int PIN_LED = 2;             // LED de usuario (o uno externo)
constexpr uint32_t PERIODO_WS_MS = 500;  // panel: 2 actualizaciones/s

AsyncWebServer servidor(80);
AsyncWebSocket ws("/ws");
volatile bool led = false;
constexpr int MUESTRAS = 60;
int8_t historial[MUESTRAS];            // búfer circular de RSSI
int escritas = 0;                      // total escrito (no se reinicia)
portMUX_TYPE cerrojo = portMUX_INITIALIZER_UNLOCKED;

// Estado de la placa en JSON: lo usan la API y el WebSocket.
void estado(JsonDocument& doc) {
  doc["placa"] = WiFi.getHostname();
  doc["uptime_s"] = millis() / 1000;
  doc["rssi"] = WiFi.RSSI();
  doc["led"] = (bool)led;
  doc["temperatura"] = temperatureRead();   // sensor interno, aprox.
  doc["clientes_ws"] = ws.count();
}

void ponerLed(bool v) {
  led = v;
  digitalWrite(PIN_LED, v);
}

// Mensajes que llegan del navegador por el WebSocket: {"led":true}
void alWS(AsyncWebSocket* s, AsyncWebSocketClient* c, AwsEventType t,
          void* arg, uint8_t* datos, size_t n) {
  if (t != WS_EVT_DATA) return;
  auto* info = (AwsFrameInfo*)arg;
  if (!info->final || info->index != 0 || info->opcode != WS_TEXT) {
    return;                            // solo tramas de texto enteras
  }
  JsonDocument doc;
  if (deserializeJson(doc, datos, n)) return;
  if (doc["led"].is<bool>()) ponerLed(doc["led"]);
}

void rutas() {
  // Páginas estáticas: / sirve data/index.html desde LittleFS.
  servidor.serveStatic("/", LittleFS, "/").setDefaultFile("index.html");
  servidor.on("/api/estado", HTTP_GET, [](AsyncWebServerRequest* r) {
    JsonDocument doc;
    estado(doc);
    String json;
    serializeJson(doc, json);
    r->send(200, "application/json", json);
  });
  // GET /api/historial: {"periodo_s":1,"rssi":[más antiguo ... último]}
  servidor.on("/api/historial", HTTP_GET, [](AsyncWebServerRequest* r) {
    int8_t copia[MUESTRAS];
    portENTER_CRITICAL(&cerrojo);      // copia rápida, sin reservar
    int n = min(escritas, MUESTRAS);   // memoria dentro del cerrojo
    for (int i = 0; i < n; i++) {
      copia[i] = historial[(escritas - n + i) % MUESTRAS];
    }
    portEXIT_CRITICAL(&cerrojo);
    JsonDocument doc;
    doc["periodo_s"] = 1;
    JsonArray a = doc["rssi"].to<JsonArray>();
    for (int i = 0; i < n; i++) a.add(copia[i]);
    String json;
    serializeJson(doc, json);
    r->send(200, "application/json", json);
  });
  // POST /api/led con {"encendido": true|false}
  auto* h = new AsyncCallbackJsonWebHandler(
      "/api/led", [](AsyncWebServerRequest* r, JsonVariant& cuerpo) {
        if (!cuerpo["encendido"].is<bool>()) {
          r->send(400, "application/json",
                  "{\"error\":\"falta encendido\"}");
          return;
        }
        ponerLed(cuerpo["encendido"]);
        r->send(200, "application/json",
                led ? "{\"led\":true}" : "{\"led\":false}");
      });
  h->setMethod(HTTP_POST);
  servidor.addHandler(h);
  servidor.onNotFound([](AsyncWebServerRequest* r) {
    r->send(404, "text/plain", "no existe");
  });
  ws.onEvent(alWS);
  servidor.addHandler(&ws);
}

void setup() {
  Serial.begin(115200);
  delay(1000);
  pinMode(PIN_LED, OUTPUT);
  if (!LittleFS.begin(false)) {
    Serial.println("LittleFS vacío: sube data/ con «uploadfs»");
  }
  WiFi.mode(WIFI_STA);
  WiFi.setHostname("placa");
  WiFi.setAutoReconnect(true);
  WiFi.begin(WIFI_SSID, WIFI_CLAVE);
  uint32_t t0 = millis();
  while (!WiFi.isConnected() && millis() - t0 < 20000) delay(100);
  MDNS.begin("placa");
  MDNS.addService("http", "tcp", 80);
  rutas();
  servidor.begin();
  Serial.printf("http://placa.local  http://%s\n",
                WiFi.localIP().toString().c_str());
}

void loop() {
  static uint32_t ultimo = 0, ultimaMuestra = 0;
  if (millis() - ultimaMuestra >= 1000) {
    ultimaMuestra = millis();
    int8_t rssi = WiFi.RSSI();         // fuera del cerrojo
    portENTER_CRITICAL(&cerrojo);
    historial[escritas % MUESTRAS] = rssi;
    escritas++;
    portEXIT_CRITICAL(&cerrojo);
  }
  if (millis() - ultimo < PERIODO_WS_MS) return;
  ultimo = millis();
  ws.cleanupClients();                 // libera clientes caídos
  if (ws.count() == 0) return;
  JsonDocument doc;
  estado(doc);
  String json;
  serializeJson(doc, json);
  ws.textAll(json);                    // a todos los navegadores
}
