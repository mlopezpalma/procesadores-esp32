// 59b — Placa para el panel MQTT del navegador. Publica:
//   libro/<id>/estado       online | offline (retenido, last will)
//   libro/<id>/temperatura  {"temp":…,"n":…,"rssi":…} cada 10 s
//   libro/<id>/rele         ON | OFF (retenido)
//   libro/<id>/info         {"ip":…,"chip":…,"version":…} (retenido)
// y obedece libro/<id>/rele/set (ON, OFF, TOGGLE).
#include <Arduino.h>
#include <espMqttClient.h>
#include "red.h"
#if __has_include("secretos.h")
#include "secretos.h"
#else
#include "secretos.ejemplo.h"
#endif

#if CONFIG_IDF_TARGET_ESP32C3
constexpr int PIN_RELE = 7;    // LED con 330 Ω (o módulo de relé)
#else
constexpr int PIN_RELE = 18;
#endif
constexpr uint32_t PERIODO_MS = 10000;   // una medida cada 10 s
constexpr const char* VERSION = "1.0";

espMqttClient mqtt;
String base, idCliente;
volatile bool rele = false, avisarRele = false, conectado = false;
uint32_t ultimoIntento = 0, ultimaMedida = 0, secuencia = 0;

String tema(const char* que) { return base + "/" + que; }

void alConectar(bool sesionPresente) {
  conectado = true;
  mqtt.subscribe(tema("rele/set").c_str(), 1);
  mqtt.publish(tema("estado").c_str(), 1, true, "online");
  char info[128];
  snprintf(info, sizeof info,
           "{\"ip\":\"%s\",\"chip\":\"%s\",\"version\":\"%s\"}",
           WiFi.localIP().toString().c_str(), ESP.getChipModel(),
           VERSION);
  mqtt.publish(tema("info").c_str(), 1, true, info);
  avisarRele = true;           // el estado del relé, también retenido
}

void alDesconectar(espMqttClientTypes::DisconnectReason) {
  conectado = false;
}

// Corre en la tarea del cliente MQTT: solo cambia el relé y avisa.
void alRecibir(const espMqttClientTypes::MessageProperties&,
               const char*, const uint8_t* datos, size_t largo,
               size_t indice, size_t total) {
  if (indice + largo != total || total > 8) return;
  char o[9] = {0};
  memcpy(o, datos, largo);
  if (strcasecmp(o, "ON") == 0) rele = true;
  else if (strcasecmp(o, "OFF") == 0) rele = false;
  else if (strcasecmp(o, "TOGGLE") == 0) rele = !rele;
  else return;
  digitalWrite(PIN_RELE, rele);
  avisarRele = true;
}

void setup() {
  Serial.begin(115200);
  pinMode(PIN_RELE, OUTPUT);
  red::iniciar(WIFI_SSID, WIFI_CLAVE);
  base = "libro/" + red::idPlaca();
  idCliente = "placa-" + red::idPlaca();
  static String temaEstado = tema("estado");   // vive siempre
  mqtt.setServer(MQTT_HOST, MQTT_PUERTO)
      .setClientId(idCliente.c_str())
      .setKeepAlive(15)
      .setWill(temaEstado.c_str(), 1, true, "offline")
      .onConnect(alConectar)
      .onDisconnect(alDesconectar)
      .onMessage(alRecibir);
  if (strlen(MQTT_USUARIO) > 0) {
    mqtt.setCredentials(MQTT_USUARIO, MQTT_CLAVE);
  }
  Serial.printf("Placa %s; órdenes en %s\n", base.c_str(),
                tema("rele/set").c_str());
}

void loop() {
  bool wifi = red::mantener();
  if (wifi && !conectado && millis() - ultimoIntento > 5000) {
    ultimoIntento = millis();
    mqtt.connect();            // no bloquea: avisa en alConectar
  }
  if (!conectado) return;
  if (avisarRele) {
    avisarRele = false;
    mqtt.publish(tema("rele").c_str(), 1, true, rele ? "ON" : "OFF");
  }
  if (millis() - ultimaMedida >= PERIODO_MS) {
    ultimaMedida = millis();
    char carga[96];
    snprintf(carga, sizeof carga,
             "{\"temp\":%.1f,\"n\":%lu,\"rssi\":%d}",
             temperatureRead(), (unsigned long)++secuencia,
             WiFi.RSSI());
    mqtt.publish(tema("temperatura").c_str(), 0, false, carga);
  }
}
