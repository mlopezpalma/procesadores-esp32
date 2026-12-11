// Capítulo 71f — La placa que obedece al modelo, pero no a ciegas.
// La pasarela (python/llm/herramientas.py) publica las órdenes que el
// modelo propone y que ella ha validado en libro/<placa>/llm/orden:
//   {"orden": "luz", "valor": 40, "id": 7}
// La placa las valida otra vez con ordenes_libro.h (lista blanca,
// rango, orden repetida y relé que conmuta demasiado deprisa), las
// aplica y publica su estado retenido en libro/<placa>/llm/estado.
#include <Arduino.h>
#include <ArduinoJson.h>
#include <WiFi.h>
#include <espMqttClient.h>
#include <llm_libro.h>
#if __has_include("secretos.h")
#include "secretos.h"
#else
#include "secretos.ejemplo.h"
#endif
#include "red.h"

#if CONFIG_IDF_TARGET_ESP32
constexpr int PIN_LUZ = 23, PIN_RELE = 19;
#elif CONFIG_IDF_TARGET_ESP32C3
constexpr int PIN_LUZ = 10, PIN_RELE = 4;
#elif CONFIG_IDF_TARGET_ESP32C6
constexpr int PIN_LUZ = 10, PIN_RELE = 11;
#else  // S2 y S3
constexpr int PIN_LUZ = 9, PIN_RELE = 10;
#endif
constexpr uint32_t PWM_HZ = 5000;  // LEDC: 5 kHz, 10 bits
constexpr uint8_t PWM_BITS = 10;

espMqttClient mqtt;
const String base = String("libro/") + PLACA + "/llm/";
const String temaOrden = base + "orden", temaEstado = base + "estado";
const String idCliente = String("llm-") + PLACA;
ordenes::Guardian guardian;
int luz = 0, rele = 0;
char pendiente[128];               // la orden pasa del callback a
volatile bool hayOrden = false;    // loop(): nada lento en el callback
volatile bool conectado = false;
uint32_t ultimoIntento = 0, ultimoEstado = 0;

void alConectar(bool) {
  conectado = true;
  mqtt.subscribe(temaOrden.c_str(), 1);
}
void alDesconectar(espMqttClientTypes::DisconnectReason) {
  conectado = false;
}
void alRecibir(const espMqttClientTypes::MessageProperties&,
               const char*, const uint8_t* datos, size_t largo,
               size_t indice, size_t total) {
  if (hayOrden || indice != 0 || total >= sizeof pendiente) return;
  memcpy(pendiente, datos, largo);
  pendiente[largo] = '\0';
  hayOrden = true;
}

void publicarEstado() {
  char j[96];
  snprintf(j, sizeof j, "{\"luz\":%d,\"rele\":%d,\"temp\":%.1f}", luz,
           rele, temperatureRead());
  mqtt.publish(temaEstado.c_str(), 1, true, j);
  ultimoEstado = millis();
}

// Decodifica, valida, aplica. Cualquier fallo se escribe y se ignora.
void atender(const char* texto) {
  JsonDocument d;
  ordenes::Orden o;
  const char* mal = nullptr;
  if (deserializeJson(d, texto)) {
    mal = "JSON no válido";
  } else if (!d["valor"].is<long>() || !d["id"].is<long>()) {
    mal = "faltan valor o id enteros";
  } else {
    mal = ordenes::validar(d["orden"], d["valor"], d["id"], o);
  }
  if (!mal) mal = guardian.admitir(o, millis());
  if (mal) {
    Serial.printf("Rechazada (%s): %s\n", mal, texto);
    return;
  }
  if (o.tipo == ordenes::Tipo::LUZ) {
    luz = o.valor;
    ledcWrite(PIN_LUZ, luz * ((1 << PWM_BITS) - 1) / 100);
  } else if (o.tipo == ordenes::Tipo::RELE) {
    rele = o.valor;
    digitalWrite(PIN_RELE, rele);
  }
  Serial.printf("Aplicada: %s\n", texto);
  publicarEstado();
}

void setup() {
  Serial.begin(115200);
  pinMode(PIN_RELE, OUTPUT);
  digitalWrite(PIN_RELE, LOW);
  ledcAttach(PIN_LUZ, PWM_HZ, PWM_BITS);
  ledcWrite(PIN_LUZ, 0);
  red::iniciar(WIFI_SSID, WIFI_CLAVE);
  mqtt.setServer(MQTT_HOST, MQTT_PUERTO)
      .setClientId(idCliente.c_str())
      .onConnect(alConectar)
      .onDisconnect(alDesconectar)
      .onMessage(alRecibir);
  if (strlen(MQTT_USUARIO) > 0) mqtt.setCredentials(MQTT_USUARIO,
                                                     MQTT_CLAVE);
  Serial.printf("Órdenes en %s\n", temaOrden.c_str());
}

void loop() {
  bool wifi = red::mantener();
  if (wifi && !conectado && millis() - ultimoIntento > 5000) {
    ultimoIntento = millis();
    mqtt.connect();
  }
  if (hayOrden) {
    atender(pendiente);
    hayOrden = false;
  }
  if (conectado && millis() - ultimoEstado > 60000) publicarEstado();
}
