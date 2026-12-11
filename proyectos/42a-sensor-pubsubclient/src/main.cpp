// Capítulo 42, proyecto 42a: sensor que publica por MQTT.
// Cliente PubSubClient 2.8 (síncrono, MQTT 3.1.1). Publica la
// temperatura interna del chip en JSON cada PERIODO_MS, anuncia
// «online» retenido al conectar y deja «offline» como last will.
#include <Arduino.h>
#include <ArduinoJson.h>
#include <PubSubClient.h>
#include <WiFi.h>
#if __has_include("secretos.h")
#include "secretos.h"
#else
#include "secretos.ejemplo.h"
#endif
#include "red.h"

constexpr uint32_t PERIODO_MS = 10000;  // una medida cada 10 s
constexpr uint16_t KEEP_ALIVE_S = 15;   // PINGREQ si no hay tráfico

WiFiClient tcp;
PubSubClient mqtt(tcp);
String base;                    // «libro/a1b2c3»
uint32_t ultimaMedida = 0;
uint32_t ultimoIntentoMqtt = 0;
uint32_t secuencia = 0;

bool conectarMqtt() {
  String id = "sensor-" + red::idPlaca();
  String temaEstado = base + "/estado";
  bool conUsuario = strlen(MQTT_USUARIO) > 0;
  // connect(id, usuario, clave, temaWill, qosWill, retainWill,
  //         mensajeWill, sesionLimpia)
  bool ok = mqtt.connect(id.c_str(),
                         conUsuario ? MQTT_USUARIO : nullptr,
                         conUsuario ? MQTT_CLAVE : nullptr,
                         temaEstado.c_str(), 1, true, "offline",
                         true);
  if (!ok) {
    Serial.printf("MQTT: fallo, estado %d\n", mqtt.state());
    return false;
  }
  mqtt.publish(temaEstado.c_str(), "online", true);  // retenido
  Serial.printf("MQTT: conectado como %s\n", id.c_str());
  return true;
}

void publicarMedida() {
  JsonDocument doc;               // ArduinoJson 7: sin tamaño fijo
  doc["temp"] = serialized(String(temperatureRead(), 1));
  doc["n"] = ++secuencia;
  doc["rssi"] = WiFi.RSSI();
  doc["heap"] = ESP.getFreeHeap();
  char carga[128];
  size_t largo = serializeJson(doc, carga, sizeof carga);
  String tema = base + "/temperatura";
  bool ok = mqtt.publish(tema.c_str(),
                         reinterpret_cast<uint8_t*>(carga), largo);
  Serial.printf("%s %s %s\n", ok ? "->" : "!!", tema.c_str(), carga);
}

void setup() {
  Serial.begin(115200);
  red::iniciar(WIFI_SSID, WIFI_CLAVE);
  base = "libro/" + red::idPlaca();
  Serial.printf("Placa %s\n", base.c_str());
  if (strlen(WIFI_SSID) == 0) {
    Serial.println("Rellena include/secretos.h (WIFI_SSID vacío)");
  }
  mqtt.setServer(MQTT_HOST, MQTT_PUERTO);
  mqtt.setKeepAlive(KEEP_ALIVE_S);
  mqtt.setBufferSize(512);  // 256 B por defecto: corto para JSON
}

void loop() {
  if (!red::mantener()) {
    return;                       // sin WiFi no hay nada que hacer
  }
  if (!mqtt.connected()) {
    // un intento cada 5 s como mucho: connect() bloquea hasta 15 s
    if (millis() - ultimoIntentoMqtt > 5000) {
      ultimoIntentoMqtt = millis();
      conectarMqtt();
    }
    return;
  }
  mqtt.loop();                    // lee, contesta PINGRESP, keep alive
  if (millis() - ultimaMedida >= PERIODO_MS) {
    ultimaMedida = millis();
    publicarMedida();
  }
}
