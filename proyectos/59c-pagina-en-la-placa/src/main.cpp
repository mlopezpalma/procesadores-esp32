// 59c — La página la sirve el propio ESP32. Los archivos están en
// LittleFS comprimidos (index.html.gz…): la biblioteca los manda
// con «Content-Encoding: gzip» y un ETag, y el navegador solo los
// vuelve a pedir enteros si cambian. Además: GET /api/estado,
// POST /api/led (valor=0|1) y un WebSocket en /ws cada segundo.
#include <Arduino.h>
#include <WiFi.h>
#include <ESPmDNS.h>
#include <LittleFS.h>
#include <ESPAsyncWebServer.h>
#if __has_include("secretos.h")
#include "secretos.h"
#else
#include "secretos.ejemplo.h"
#endif

#if CONFIG_IDF_TARGET_ESP32C3
constexpr int PIN_LED = 7;     // LED con 330 Ω a GND
#else
constexpr int PIN_LED = 18;
#endif
constexpr uint32_t PERIODO_WS_MS = 1000;
// true solo mientras desarrollas la página en el PC (?placa=IP):
// la placa añade Access-Control-Allow-Origin. Vuelve a false.
constexpr bool CORS_DESARROLLO = false;

AsyncWebServer servidor(80);
AsyncWebSocket ws("/ws");
volatile bool led = false;

// El mismo JSON para la API y para el WebSocket.
String estado() {
  char s[128];
  snprintf(s, sizeof s,
           "{\"t\":%lu,\"temp\":%.1f,\"rssi\":%d,\"led\":%s,"
           "\"clientes\":%u}", (unsigned long)millis(),
           temperatureRead(), WiFi.RSSI(), led ? "true" : "false",
           (unsigned)ws.count());
  return String(s);
}

void rutas() {
  // «/» → /index.html.gz. Cache-Control: no-cache obliga al
  // navegador a preguntar; si el ETag coincide, la placa contesta
  // 304 sin cuerpo.
  servidor.serveStatic("/", LittleFS, "/")
      .setDefaultFile("index.html")
      .setCacheControl("no-cache");
  servidor.on("/api/estado", HTTP_GET, [](AsyncWebServerRequest* r) {
    r->send(200, "application/json", estado());
  });
  servidor.on("/api/led", HTTP_POST, [](AsyncWebServerRequest* r) {
    if (!r->hasParam("valor", true)) {
      r->send(400, "text/plain", "falta valor");
      return;
    }
    led = r->getParam("valor", true)->value() == "1";
    digitalWrite(PIN_LED, led);
    r->send(200, "application/json", estado());
  });
  servidor.onNotFound([](AsyncWebServerRequest* r) {
    r->send(404, "text/plain", "no existe");
  });
  servidor.addHandler(&ws);
  if (CORS_DESARROLLO) {
    DefaultHeaders::Instance().addHeader(
        "Access-Control-Allow-Origin", "*");
  }
}

void setup() {
  Serial.begin(115200);
  pinMode(PIN_LED, OUTPUT);
  if (!LittleFS.begin(false)) {
    Serial.println("LittleFS vacío: sube data/ con -t uploadfs");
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
  static uint32_t ultimo = 0;
  if (millis() - ultimo < PERIODO_WS_MS) return;
  ultimo = millis();
  ws.cleanupClients();         // libera los navegadores que se fueron
  if (ws.count() > 0) ws.textAll(estado());
}
