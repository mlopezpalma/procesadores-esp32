// Capítulo 72c — p20 corregido. Las líneas «CORREGIDO» son los
// cambios respecto a ia-original/main.cpp, el código de la IA.
// Cliente MQTT con espMqttClient (ESP32-C3).
// - Publica {"temp":x,"n":secuencia} cada 30 s con QoS 0 en
//   libro/<id>/temperatura; <id> = 3 ultimos bytes de la MAC.
// - Se suscribe con QoS 1 a libro/<id>/rele/set (ON / OFF) y publica el
//   estado retenido en libro/<id>/rele.
// - Last will "offline" retenido en libro/<id>/estado; "online"
//   al conectar.
// - Sesion persistente con identificador de cliente fijo.
// - Reconexion WiFi y MQTT sin bloquear, con millis().

#include <Arduino.h>
#include <ArduinoJson.h>
#include <WiFi.h>
#include <espMqttClient.h>

#if __has_include("secretos.h")
#include "secretos.h"
#else
#include "secretos.ejemplo.h"
#endif

// Pines.
constexpr uint8_t PIN_RELE = 4;
constexpr uint32_t PERIODO_PUBLICACION_MS = 30000;
constexpr uint32_t REINTENTO_WIFI_MS = 5000;
constexpr uint32_t REINTENTO_MQTT_MS = 3000;

espMqttClient mqtt;
char id[7];                 // tres bytes en hexadecimal
char tema_temp[48];
char tema_rele_set[48];
char tema_rele[48];
char tema_estado[48];
char cliente_id[24];

uint32_t secuencia = 0;
uint32_t ultima_publicacion_ms = 0;
uint32_t ultimo_intento_wifi_ms = 0;
uint32_t ultimo_intento_mqtt_ms = 0;

// Peticiones pendientes: los callbacks solo marcan y el bucle publica.
volatile bool pedir_estado_rele = false;
volatile bool mqtt_conectado = false;
volatile bool pedir_online = false;
volatile int orden_rele = -1;   // -1 nada, 0 OFF, 1 ON
volatile bool pedir_suscripcion = false;

// Construye los temas a partir de la MAC.
void construir_temas() {
  uint8_t mac[6];
  WiFi.macAddress(mac);
  snprintf(id, sizeof(id), "%02x%02x%02x", mac[3], mac[4], mac[5]);
  snprintf(tema_temp, sizeof(tema_temp), "libro/%s/temperatura", id);
  snprintf(tema_rele_set, sizeof(tema_rele_set), "libro/%s/rele/set",
           id);
  snprintf(tema_rele, sizeof(tema_rele), "libro/%s/rele", id);
  snprintf(tema_estado, sizeof(tema_estado), "libro/%s/estado", id);
  snprintf(cliente_id, sizeof(cliente_id), "libro-%s", id);
}

void alConectar(bool sesion_presente) {
  mqtt_conectado = true;
  pedir_online = true;
  // CORREGIDO (no lo ve el compilador): con sesión persistente el
  // broker ya recuerda la suscripción; solo se pide si no la hay.
  pedir_suscripcion = !sesion_presente;
  pedir_estado_rele = true;
}

// CORREGIDO: el tipo está dentro de espMqttClientTypes (ver
// espMqttClient/src/TypeDefs.h); la IA inventó el nombre.
void alDesconectar(espMqttClientTypes::DisconnectReason motivo) {
  mqtt_conectado = false;
}

// Solo guarda la orden; la accion se hace en loop().
void alMensaje(const espMqttClientTypes::MessageProperties &props,
               const char *topic, const uint8_t *payload, size_t len,
               size_t index, size_t total) {
  if (strcmp(topic, tema_rele_set) != 0) return;
  if (len == 2 && strncmp((const char *)payload, "ON", 2) == 0) {
    orden_rele = 1;
  } else if (len == 3 &&
             strncmp((const char *)payload, "OFF", 3) == 0) {
    orden_rele = 0;
  }
}

void iniciar_mqtt() {
  mqtt.setServer(MQTT_HOST, MQTT_PUERTO);
  mqtt.setClientId(cliente_id);
  mqtt.setCleanSession(false);          // sesion persistente
  mqtt.setWill(tema_estado, 1, true, "offline");
  mqtt.onConnect(alConectar);
  mqtt.onDisconnect(alDesconectar);
  mqtt.onMessage(alMensaje);
}

// Publica el estado del rele retenido.
void publicar_rele() {
  if (!mqtt_conectado) return;
  mqtt.publish(tema_rele, 1, true,
               digitalRead(PIN_RELE) ? "ON" : "OFF");
}

void publicar_temperatura() {
  if (!mqtt_conectado) return;
  JsonDocument doc;
  doc["temp"] = temperatureRead();
  doc["n"] = secuencia++;
  char buf[64];
  size_t n = serializeJson(doc, buf, sizeof(buf));
  // CORREGIDO: con largo, la carga es const uint8_t*, no char*
  mqtt.publish(tema_temp, 0, false, (const uint8_t *)buf, n);
}

void setup() {
  Serial.begin(115200);
  pinMode(PIN_RELE, OUTPUT);
  digitalWrite(PIN_RELE, LOW);

  WiFi.mode(WIFI_STA);
  WiFi.begin(WIFI_SSID, WIFI_PASS);
  construir_temas();
  iniciar_mqtt();
}

void loop() {
  uint32_t ahora = millis();

  // Reconexion WiFi sin bloquear.
  if (WiFi.status() != WL_CONNECTED) {
    if (ahora - ultimo_intento_wifi_ms >= REINTENTO_WIFI_MS) {
      ultimo_intento_wifi_ms = ahora;
      WiFi.reconnect();
    }
    return;
  }

  // Reconexion MQTT sin bloquear.
  // CORREGIDO: no existe connecting(); disconnected() es true solo
  // cuando no hay conexión ni intento en curso.
  if (mqtt.disconnected()) {
    if (ahora - ultimo_intento_mqtt_ms >= REINTENTO_MQTT_MS) {
      ultimo_intento_mqtt_ms = ahora;
      mqtt.connect();
    }
  }

  // Acciones pedidas por los callbacks, fuera de ellos.
  if (orden_rele >= 0) {
    digitalWrite(PIN_RELE, orden_rele ? HIGH : LOW);
    orden_rele = -1;
    publicar_rele();
  }
  if (pedir_estado_rele) {
    pedir_estado_rele = false;
    publicar_rele();
  }
  if (pedir_suscripcion) {   // CORREGIDO: fuera del callback
    pedir_suscripcion = false;
    mqtt.subscribe(tema_rele_set, 1);
  }
  if (pedir_online) {
    pedir_online = false;
    mqtt.publish(tema_estado, 1, true, "online");
  }

  if (ahora - ultima_publicacion_ms >= PERIODO_PUBLICACION_MS) {
    ultima_publicacion_ms = ahora;
    publicar_temperatura();
  }
}
