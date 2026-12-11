// Capítulo 43, proyecto 43a: descubrimiento en Home Assistant.
// Publica una carga «por dispositivo» (homeassistant/device/<id>/
// config) con cuatro componentes: temperatura (sensor), relé
// (switch), LED regulable (light) y periodo de medida (number).
// Es la misma carga que construye python/mqtt/ha.py.
#include <Arduino.h>
#include <ArduinoJson.h>
#include <WiFi.h>
#include <espMqttClient.h>
#if __has_include("secretos.h")
#include "secretos.h"
#else
#include "secretos.ejemplo.h"
#endif
#include "red.h"

#if CONFIG_IDF_TARGET_ESP32
constexpr int PIN_LED = 26, PIN_RELE = 27;
#elif CONFIG_IDF_TARGET_ESP32S2
constexpr int PIN_LED = 18, PIN_RELE = 17;
#else
constexpr int PIN_LED = 4, PIN_RELE = 5;   // S3, C3 y C6
#endif

espMqttClient mqtt;
String id, base;
volatile bool conectado = false, anunciar = false;
volatile bool rele = false, luz = false;
volatile uint8_t brillo = 255;
volatile uint32_t periodoS = 30;
volatile bool cambioEstado = true;
uint32_t ultimoIntento = 0, ultimaMedida = 0;

String t(const char* sufijo) { return base + sufijo; }

void publicarDescubrimiento() {
  JsonDocument d;
  JsonObject dev = d["device"].to<JsonObject>();
  dev["identifiers"].add("libro_" + id);
  dev["name"] = "Placa del libro " + id;
  dev["manufacturer"] = "Libro ESP32";
  dev["model"] = "ESP32 + MQTT";
  dev["sw_version"] = "1.0";
  d["origin"]["name"] = "libro-esp32";
  d["availability_topic"] = t("/estado");
  d["payload_available"] = "online";
  d["payload_not_available"] = "offline";
  d["qos"] = 1;
  JsonObject c = d["components"].to<JsonObject>();
  JsonObject temp = c["temp"].to<JsonObject>();
  temp["platform"] = "sensor";
  temp["unique_id"] = "libro_" + id + "_temp";
  temp["device_class"] = "temperature";
  temp["unit_of_measurement"] = "°C";
  temp["state_topic"] = t("/temperatura");
  temp["value_template"] = "{{ value_json.temp }}";
  JsonObject sw = c["rele"].to<JsonObject>();
  sw["platform"] = "switch";
  sw["unique_id"] = "libro_" + id + "_rele";
  sw["command_topic"] = t("/rele/set");
  sw["state_topic"] = t("/rele");
  JsonObject l = c["luz"].to<JsonObject>();
  l["platform"] = "light";
  l["unique_id"] = "libro_" + id + "_luz";
  l["command_topic"] = t("/luz/set");
  l["state_topic"] = t("/luz");
  l["brightness_command_topic"] = t("/brillo/set");
  l["brightness_state_topic"] = t("/brillo");
  l["brightness_scale"] = 255;
  JsonObject n = c["periodo"].to<JsonObject>();
  n["platform"] = "number";
  n["unique_id"] = "libro_" + id + "_periodo";
  n["command_topic"] = t("/periodo/set");
  n["state_topic"] = t("/periodo");
  n["min"] = 1;
  n["max"] = 3600;
  n["unit_of_measurement"] = "s";
  String carga;
  serializeJson(d, carga);
  String tema = "homeassistant/device/" + id + "/config";
  mqtt.publish(tema.c_str(), 1, true, carga.c_str());  // retenido
  Serial.printf("Descubrimiento: %u B en %s\n", carga.length(),
                tema.c_str());
}

void alConectar(bool) {
  conectado = true;
  mqtt.subscribe(t("/+/set").c_str(), 1);         // todas las órdenes
  mqtt.subscribe("homeassistant/status", 1);       // nacimiento de HA
  anunciar = true;              // «online» y descubrimiento, en loop()
  cambioEstado = true;
}

void alRecibir(const espMqttClientTypes::MessageProperties&,
               const char* tema, const uint8_t* datos, size_t largo,
               size_t indice, size_t total) {
  if (indice != 0 || largo != total || largo > 15) {
    return;
  }
  char v[16] = {0};
  memcpy(v, datos, largo);
  String tm(tema);
  if (tm == "homeassistant/status") {
    if (strcmp(v, "online") == 0) anunciar = true;  // HA reinició
    return;
  }
  if (tm.endsWith("/rele/set")) {
    rele = strcmp(v, "ON") == 0;
  } else if (tm.endsWith("/luz/set")) {
    luz = strcmp(v, "ON") == 0;
  } else if (tm.endsWith("/brillo/set")) {
    brillo = constrain(atoi(v), 0, 255);
    luz = brillo > 0;
  } else if (tm.endsWith("/periodo/set")) {
    periodoS = constrain(atoi(v), 1, 3600);
  }
  cambioEstado = true;
}

void publicarEstado() {
  mqtt.publish(t("/rele").c_str(), 1, true, rele ? "ON" : "OFF");
  mqtt.publish(t("/luz").c_str(), 1, true, luz ? "ON" : "OFF");
  mqtt.publish(t("/brillo").c_str(), 1, true, String(brillo).c_str());
  mqtt.publish(t("/periodo").c_str(), 1, true,
               String(periodoS).c_str());
}

void setup() {
  Serial.begin(115200);
  pinMode(PIN_RELE, OUTPUT);
  ledcAttach(PIN_LED, 5000, 8);   // API 3.x: 5 kHz, 8 bits
  red::iniciar(WIFI_SSID, WIFI_CLAVE);
  id = red::idPlaca();
  base = "libro/" + id;
  static String idCliente = "ha-" + id;
  static String temaWill = base + "/estado";
  mqtt.setServer(MQTT_HOST, MQTT_PUERTO)
      .setClientId(idCliente.c_str())
      .setKeepAlive(15)
      .setWill(temaWill.c_str(), 1, true, "offline")
      .onConnect(alConectar)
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
  digitalWrite(PIN_RELE, rele);
  ledcWrite(PIN_LED, luz ? brillo : 0);
  if (!conectado) {
    delay(10);
    return;
  }
  if (anunciar) {
    anunciar = false;
    mqtt.publish(t("/estado").c_str(), 1, true, "online");
    publicarDescubrimiento();
  }
  if (cambioEstado) {
    cambioEstado = false;
    publicarEstado();
  }
  if (millis() - ultimaMedida >= periodoS * 1000UL) {
    ultimaMedida = millis();
    char c[32];
    snprintf(c, sizeof c, "{\"temp\":%.1f}", temperatureRead());
    mqtt.publish(t("/temperatura").c_str(), 0, false, c);
  }
  delay(10);
}
