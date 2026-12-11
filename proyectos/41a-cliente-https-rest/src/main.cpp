// Cliente HTTPS y REST: pide el tiempo actual a la API de Open-Meteo
// comprobando el certificado con su raíz (ISRG Root X1), lo lee con
// ArduinoJson 7 y envía la medida por POST al servidor REST del PC.
#include <Arduino.h>
#include <WiFi.h>
#include <HTTPClient.h>
#include <NetworkClientSecure.h>
#include <ArduinoJson.h>
#include "raiz_isrg_x1.h"
#if __has_include("secretos.h")
#include "secretos.h"
#else
#include "secretos.ejemplo.h"
#endif

constexpr const char* URL_TIEMPO =
    "https://api.open-meteo.com/v1/forecast?latitude=41.39"
    "&longitude=2.11&current=temperature_2m,relative_humidity_2m";
constexpr uint32_t PERIODO_MS = 60000;

// Devuelve true y rellena t y h si la petición y el JSON van bien.
bool pedirTiempo(float& t, float& h) {
  NetworkClientSecure tls;
  tls.setCACert(RAIZ_ISRG_X1);           // nada de setInsecure()
  HTTPClient http;
  http.setTimeout(10000);
  http.useHTTP10(true);       // sin «chunked»: getStream() es JSON puro
  if (!http.begin(tls, URL_TIEMPO)) return false;
  int codigo = http.GET();
  if (codigo != HTTP_CODE_OK) {
    Serial.printf("GET: %d %s\n", codigo,
                  http.errorToString(codigo).c_str());
    http.end();
    return false;
  }
  // Filtro: solo se guarda lo que interesa del JSON (menos RAM).
  JsonDocument filtro;
  filtro["current"]["temperature_2m"] = true;
  filtro["current"]["relative_humidity_2m"] = true;
  JsonDocument doc;
  DeserializationError e = deserializeJson(
      doc, http.getStream(), DeserializationOption::Filter(filtro));
  http.end();
  if (e) {
    Serial.printf("JSON: %s\n", e.c_str());
    return false;
  }
  t = doc["current"]["temperature_2m"] | NAN;
  h = doc["current"]["relative_humidity_2m"] | NAN;
  return !isnan(t) && !isnan(h);
}

// POST {"placa":..., "temperatura":..., "humedad":...} al PC.
void enviarAlPC(float t, float h) {
  if (strlen(URL_PC) == 0) return;
  JsonDocument doc;
  doc["placa"] = WiFi.getHostname();
  doc["temperatura"] = t;
  doc["humedad"] = h;
  String cuerpo;
  serializeJson(doc, cuerpo);
  HTTPClient http;
  http.begin(URL_PC);
  http.addHeader("Content-Type", "application/json");
  int codigo = http.POST(cuerpo);
  Serial.printf("POST al PC: %d %s\n", codigo,
                http.getString().c_str());
  http.end();
}

void setup() {
  Serial.begin(115200);
  delay(1000);
  WiFi.mode(WIFI_STA);
  WiFi.setAutoReconnect(true);
  WiFi.begin(WIFI_SSID, WIFI_CLAVE);
}

void loop() {
  static uint32_t ultimo = 0;
  if (!WiFi.isConnected()) return;
  if (ultimo != 0 && millis() - ultimo < PERIODO_MS) return;
  ultimo = millis();
  float t, h;
  uint32_t t0 = millis();
  if (pedirTiempo(t, h)) {
    Serial.printf("%.1f °C  %.0f %%  (%lu ms con TLS)\n", t, h,
                  millis() - t0);
    enviarAlPC(t, h);
  }
}
