// OTA de dos maneras y con vuelta atrás (rollback):
// 1) ArduinoOTA: el PC empuja el firmware (pio run -t upload con
//    upload_protocol = espota), protegido con clave.
// 2) Por HTTP: la placa pregunta cada hora al PC si hay una versión
//    nueva y la descarga ella sola.
// El firmware nuevo arranca «pendiente de verificar»: si en 2 min no
// consigue red, se marca inválido y el cargador vuelve al anterior.
#include <Arduino.h>
#include <WiFi.h>
#include <ArduinoOTA.h>
#include <HTTPClient.h>
#include <HTTPUpdate.h>
#include <esp_ota_ops.h>
#include <ArduinoJson.h>
#if __has_include("secretos.h")
#include "secretos.h"
#else
#include "secretos.ejemplo.h"
#endif

constexpr const char* VERSION = "1.0.0";
constexpr uint32_t PLAZO_VERIFICAR_MS = 120000;  // 2 min para validar
constexpr uint32_t ESTABLE_MS = 30000;   // 30 s con red = imagen buena
constexpr uint32_t PERIODO_HTTP_MS = 3600000;    // cada hora

bool pendiente = false;                  // imagen por verificar

// El núcleo (esp32-hal-misc.c, en C) llama a esto antes de setup():
// con true, la verificación la hace el programa y no el arranque.
// extern "C": sin él, C++ cambia el nombre y no sustituye al débil.
extern "C" bool verifyRollbackLater() { return true; }

void comprobarImagen() {
  const esp_partition_t* p = esp_ota_get_running_partition();
  esp_ota_img_states_t e;
  pendiente = esp_ota_get_state_partition(p, &e) == ESP_OK &&
              e == ESP_OTA_IMG_PENDING_VERIFY;
  Serial.printf("versión %s en %s%s\n", VERSION, p->label,
                pendiente ? " (pendiente de verificar)" : "");
}

void verificar() {
  static uint32_t conRedDesde = 0;
  if (!pendiente) return;
  if (WiFi.isConnected()) {
    if (conRedDesde == 0) conRedDesde = millis();
    if (millis() - conRedDesde > ESTABLE_MS) {
      esp_ota_mark_app_valid_cancel_rollback();
      pendiente = false;
      Serial.println("imagen nueva validada");
    }
  } else {
    conRedDesde = 0;
  }
  if (pendiente && millis() > PLAZO_VERIFICAR_MS) {
    Serial.println("la imagen nueva no funciona: vuelta atrás");
    esp_ota_mark_app_invalid_rollback_and_reboot();
  }
}

void prepararArduinoOTA() {
  ArduinoOTA.setHostname("placa");
  ArduinoOTA.setPassword(OTA_CLAVE);
  ArduinoOTA.onStart([]() { Serial.println("OTA: empieza"); });
  ArduinoOTA.onEnd([]() { Serial.println("OTA: fin, reinicio"); });
  ArduinoOTA.onError([](ota_error_t e) {
    Serial.printf("OTA: error %u\n", e);
  });
  ArduinoOTA.begin();
}

// Pregunta al servidor si hay una versión distinta y la instala.
void buscarActualizacion() {
  if (strlen(URL_VERSION) == 0) return;
  HTTPClient http;
  http.begin(URL_VERSION);
  if (http.GET() != HTTP_CODE_OK) {
    http.end();
    return;
  }
  JsonDocument doc;
  bool mal = deserializeJson(doc, http.getString()) !=
             DeserializationError::Ok;
  http.end();
  const char* nueva = doc["version"] | "";
  const char* url = doc["url"] | "";
  if (mal || strlen(url) == 0 || strcmp(nueva, VERSION) == 0) return;
  Serial.printf("versión %s disponible: %s\n", nueva, url);
  WiFiClient cliente;
  t_httpUpdate_return r = httpUpdate.update(cliente, url, VERSION);
  if (r == HTTP_UPDATE_FAILED) {
    Serial.printf("fallo: %s\n",
                  httpUpdate.getLastErrorString().c_str());
  }                                     // si va bien, reinicia
}

void setup() {
  Serial.begin(115200);
  delay(1000);
  comprobarImagen();
  WiFi.mode(WIFI_STA);
  WiFi.setAutoReconnect(true);
  WiFi.begin(WIFI_SSID, WIFI_CLAVE);
}

void loop() {
  static uint32_t ultimaBusqueda = 0;
  static bool otaListo = false;
  if (!otaListo && WiFi.isConnected()) {
    prepararArduinoOTA();                // necesita red para arrancar
    otaListo = true;
  }
  if (otaListo) ArduinoOTA.handle();
  verificar();
  if (WiFi.isConnected() && !pendiente &&
      (ultimaBusqueda == 0 ||
       millis() - ultimaBusqueda > PERIODO_HTTP_MS)) {
    ultimaBusqueda = millis();
    buscarActualizacion();
  }
}
