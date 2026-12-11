// Capítulo 79 — Nodo de dos relés para el panel domótico (79a).
// Obedece «ON»/«OFF» en casa/nodo-reles/rN/set, confirma con el
// estado retenido en …/estado, avisa de su caída con la última
// voluntad y se anuncia en Home Assistant (descubrimiento por
// dispositivo, capítulo «MQTT avanzado»). Recuerda el estado en NVS.
#include <Arduino.h>
#include <ArduinoJson.h>
#include <Preferences.h>
#include <atomic>
#include <WiFi.h>
#include <espMqttClient.h>
#if __has_include("secretos.h")
#include "secretos.h"
#else
#include "secretos.ejemplo.h"
#endif

#if CONFIG_IDF_TARGET_ESP32
constexpr uint8_t PIN_RELE[2] = {26, 27};
#elif CONFIG_IDF_TARGET_ESP32C6
constexpr uint8_t PIN_RELE[2] = {18, 19};  // 4 y 5 son de arranque
#else                                      // S3 y C3
constexpr uint8_t PIN_RELE[2] = {4, 5};
#endif
constexpr bool ACTIVO_BAJO = true;  // entrada IN del módulo con opto
constexpr const char* BASE = "casa/nodo-reles";
constexpr const char* DISPONIBLE = "casa/nodo-reles/disponible";

static espMqttClient mqtt;
static Preferences nvs;
static bool estado[2];
// Lo que falta publicar: bit 0 y 1, estado de cada relé; bit 2,
// el anuncio. Lo escribe la tarea de MQTT y lo vacía loop().
static std::atomic<uint8_t> pendientes{0};

static void aplicar(int i, bool on) {
  estado[i] = on;
  digitalWrite(PIN_RELE[i], on != ACTIVO_BAJO ? HIGH : LOW);
  nvs.putBool(i ? "r2" : "r1", on);
}

static void publicarEstado(int i) {
  char t[48];
  snprintf(t, sizeof t, "%s/r%d/estado", BASE, i + 1);
  mqtt.publish(t, 1, true, estado[i] ? "ON" : "OFF");
}

// Descubrimiento por dispositivo: un JSON retenido con los dos relés
static void anunciar() {
  JsonDocument doc;
  doc["device"]["identifiers"][0] = "nodo-reles";
  doc["device"]["name"] = "Nodo de relés";
  doc["origin"]["name"] = "Libro ESP32, panel domótico";
  doc["availability_topic"] = DISPONIBLE;
  for (int i = 0; i < 2; i++) {
    char id[8], t[48];
    snprintf(id, sizeof id, "r%d", i + 1);
    JsonObject c = doc["components"][id].to<JsonObject>();
    c["platform"] = "switch";
    c["name"] = i ? "Ventilador" : "Riego";
    snprintf(t, sizeof t, "nodo-reles-%s", id);
    c["unique_id"] = t;
    snprintf(t, sizeof t, "%s/%s/set", BASE, id);
    c["command_topic"] = t;
    snprintf(t, sizeof t, "%s/%s/estado", BASE, id);
    c["state_topic"] = t;
  }
  String carga;
  serializeJson(doc, carga);
  mqtt.publish("homeassistant/device/nodo-reles/config", 1, true,
               carga.c_str());
}

static void alConectar(bool) {
  mqtt.subscribe("casa/nodo-reles/+/set", 1);
  mqtt.subscribe("homeassistant/status", 1);  // HA ha arrancado
  mqtt.publish(DISPONIBLE, 1, true, "online");
  anunciar();
  publicarEstado(0);
  publicarEstado(1);
}

// Corre en la tarea del cliente: no publica aquí, solo apunta.
static void alMensaje(const espMqttClientTypes::MessageProperties&,
                      const char* tema, const uint8_t* datos,
                      size_t n, size_t, size_t) {
  String t(tema), v((const char*)datos, n);
  if (t == "homeassistant/status") {
    if (v == "online") pendientes |= 4;      // volver a anunciarse
    return;
  }
  for (int i = 0; i < 2; i++) {
    if (t == String(BASE) + "/r" + (i + 1) + "/set" &&
        (v == "ON" || v == "OFF")) {
      aplicar(i, v == "ON");
      pendientes |= 1 << i;
    }
  }
}

void setup() {
  Serial.begin(115200);
  nvs.begin("reles");
  for (int i = 0; i < 2; i++) {
    // Nivel de «apagado» ANTES de ser salida. digitalWrite() no
    // escribe en un pin que aún no es GPIO: se usa el de ESP-IDF.
    const gpio_num_t g = static_cast<gpio_num_t>(PIN_RELE[i]);
    gpio_set_level(g, ACTIVO_BAJO ? 1 : 0);
    pinMode(PIN_RELE[i], OUTPUT);
    aplicar(i, nvs.getBool(i ? "r2" : "r1", false));
  }
  WiFi.begin(WIFI_SSID, WIFI_CLAVE);
  mqtt.setServer(MQTT_SERVIDOR, MQTT_PUERTO);
  mqtt.setCredentials(MQTT_USUARIO, MQTT_CLAVE);
  mqtt.setClientId("nodo-reles");
  mqtt.setWill(DISPONIBLE, 1, true, "offline");
  mqtt.onConnect(alConectar);
  mqtt.onMessage(alMensaje);
}

void loop() {
  static uint32_t tIntento = 0;
  if (WiFi.status() == WL_CONNECTED && !mqtt.connected() &&
      millis() - tIntento > 5000) {           // reintento cada 5 s
    tIntento = millis();
    mqtt.connect();
  }
  if (mqtt.connected()) {
    const uint8_t p = pendientes.exchange(0);  // leer y vaciar a la vez
    if (p & 4) anunciar();
    for (int i = 0; i < 2; i++)
      if (p & (1 << i)) publicarEstado(i);
  }
  delay(10);
}
