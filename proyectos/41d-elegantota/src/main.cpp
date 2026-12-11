// OTA desde el navegador con ElegantOTA 4 sobre el servidor
// asíncrono: abre http://placa.local/update, elige firmware.bin y
// espera. ElegantOTA es AGPL-3.0: léelo antes de usarlo en un
// producto que distribuyas (alternativa: ArduinoOTA o HTTPUpdate).
#include <Arduino.h>
#include <WiFi.h>
#include <ESPmDNS.h>
#include <ESPAsyncWebServer.h>
#include <ElegantOTA.h>
#if __has_include("secretos.h")
#include "secretos.h"
#else
#include "secretos.ejemplo.h"
#endif

constexpr const char* VERSION = "1.0.0";
AsyncWebServer servidor(80);
uint32_t inicioOTA = 0;

void setup() {
  Serial.begin(115200);
  delay(1000);
  WiFi.mode(WIFI_STA);
  WiFi.setHostname("placa");
  WiFi.setAutoReconnect(true);
  WiFi.begin(WIFI_SSID, WIFI_CLAVE);
  uint32_t t0 = millis();
  while (!WiFi.isConnected() && millis() - t0 < 20000) delay(100);
  MDNS.begin("placa");
  servidor.on("/", HTTP_GET, [](AsyncWebServerRequest* r) {
    r->send(200, "text/plain",
            String("versión ") + VERSION + "; OTA en /update");
  });
  ElegantOTA.begin(&servidor, OTA_USUARIO, OTA_CLAVE);
  ElegantOTA.onStart([]() {
    inicioOTA = millis();
    Serial.println("OTA: empieza");
  });
  ElegantOTA.onProgress([](size_t hecho, size_t total) {
    Serial.printf("OTA: %u bytes\n", hecho);
  });
  ElegantOTA.onEnd([](bool ok) {
    Serial.printf("OTA: %s en %lu ms\n", ok ? "bien" : "MAL",
                  millis() - inicioOTA);
  });
  servidor.begin();
  Serial.printf("versión %s en http://%s/update\n", VERSION,
                WiFi.localIP().toString().c_str());
}

void loop() {
  ElegantOTA.loop();     // reinicia la placa tras una carga correcta
}
