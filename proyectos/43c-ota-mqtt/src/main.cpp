// Capítulo 43, proyecto 43c: actualización OTA ordenada por MQTT.
// Orden en libro/<id>/ota/set: {"build":12,"url":"http://…/fw.bin"}
// - Solo acepta un build mayor que el propio.
// - Informa del progreso en libro/<id>/ota/estado (retenido).
// - Tras actualizar, la imagen nueva queda «a prueba»: si en 60 s no
//   consigue conectar con el broker, el cargador vuelve a la anterior.
#include <Arduino.h>
#include <ArduinoJson.h>
#include <HTTPUpdate.h>
#include <NetworkClientSecure.h>
#include <WiFi.h>
#include <espMqttClient.h>
#include "esp_ota_ops.h"
#if __has_include("secretos.h")
#include "secretos.h"
#else
#include "secretos.ejemplo.h"
#endif
#include "red.h"

constexpr int FW_BUILD = 11;             // súbelo en cada versión
constexpr uint32_t PLAZO_VALIDAR_MS = 60000;

espMqttClient mqtt;
String base;
volatile bool conectado = false;
String urlPendiente;                     // la orden, para loop()
volatile int buildPendiente = 0;
bool aPrueba = false;                    // imagen nueva sin validar
uint32_t ultimoIntento = 0;

// El núcleo (esp32-hal-misc.c, en C) llama a esta función al arrancar:
// true = «ya validaré yo». extern "C" para que sustituya a la débil.
extern "C" bool verifyRollbackLater() { return true; }

void estado(const char* fase, int pct) {
  char c[96];
  snprintf(c, sizeof c, "{\"build\":%d,\"fase\":\"%s\",\"pct\":%d}",
           FW_BUILD, fase, pct);
  mqtt.publish((base + "/ota/estado").c_str(), 1, true, c);
}

void alRecibir(const espMqttClientTypes::MessageProperties&,
               const char*, const uint8_t* datos, size_t largo,
               size_t indice, size_t total) {
  if (indice != 0 || largo != total) {
    return;
  }
  JsonDocument d;
  if (deserializeJson(d, datos, largo)) {
    return;                                // JSON mal formado
  }
  int build = d["build"] | 0;
  const char* url = d["url"] | "";
  if (build <= FW_BUILD || strlen(url) == 0) {
    Serial.printf("OTA: build %d ignorado (tengo %d)\n", build,
                  FW_BUILD);
    return;
  }
  urlPendiente = url;
  buildPendiente = build;
}

void actualizar() {
  String url = urlPendiente;
  buildPendiente = 0;
  Serial.printf("OTA: descargando %s\n", url.c_str());
  estado("descargando", 0);
  static int ultimoPct = -1;
  httpUpdate.onProgress([](int hecho, int total) {
    int pct = total > 0 ? 100LL * hecho / total : 0;
    if (pct / 10 != ultimoPct / 10) {      // cada 10 %
      ultimoPct = pct;
      estado("descargando", pct);
    }
  });
  httpUpdate.rebootOnUpdate(false);        // primero avisamos
  NetworkClient plano;
  NetworkClientSecure seguro;
  NetworkClient* cliente = &plano;
  if (url.startsWith("https://")) {
    seguro.setCACert(OTA_CA_PEM);
    cliente = &seguro;
  }
  HTTPUpdateResult r = httpUpdate.update(*cliente, url);
  if (r == HTTP_UPDATE_OK) {
    estado("reiniciando", 100);
    delay(500);                            // que salga el mensaje
    ESP.restart();
  }
  Serial.printf("OTA: fallo %s\n",
                httpUpdate.getLastErrorString().c_str());
  estado("error", 0);
}

void setup() {
  Serial.begin(115200);
  esp_ota_img_states_t e;
  aPrueba = esp_ota_get_state_partition(esp_ota_get_running_partition(),
                                        &e) == ESP_OK &&
            e == ESP_OTA_IMG_PENDING_VERIFY;
  Serial.printf("Build %d%s\n", FW_BUILD, aPrueba ? " (a prueba)" : "");
  red::iniciar(WIFI_SSID, WIFI_CLAVE);
  base = "libro/" + red::idPlaca();
  static String id = "ota-" + red::idPlaca();
  mqtt.setServer(MQTT_HOST, MQTT_PUERTO)
      .setClientId(id.c_str())
      .setKeepAlive(15)
      .onConnect([](bool) {
        conectado = true;
        mqtt.subscribe((base + "/ota/set").c_str(), 1);
      })
      .onDisconnect([](espMqttClientTypes::DisconnectReason) {
        conectado = false;
      })
      .onMessage(alRecibir);
  if (strlen(MQTT_USUARIO) > 0) {
    mqtt.setCredentials(MQTT_USUARIO, MQTT_CLAVE);
  }
}

void loop() {
  bool wifi = red::mantener();
  if (wifi && !conectado && millis() - ultimoIntento > 5000) {
    ultimoIntento = millis();
    mqtt.connect();
  }
  if (aPrueba && conectado) {             // llega al broker: es buena
    esp_ota_mark_app_valid_cancel_rollback();
    aPrueba = false;
    estado("validada", 100);
    Serial.println("OTA: imagen validada");
  } else if (aPrueba && millis() > PLAZO_VALIDAR_MS) {
    Serial.println("OTA: sin broker en 60 s, vuelvo a la anterior");
    esp_ota_mark_app_invalid_rollback_and_reboot();
  }
  if (buildPendiente && conectado) {
    actualizar();
  }
  delay(10);
}
