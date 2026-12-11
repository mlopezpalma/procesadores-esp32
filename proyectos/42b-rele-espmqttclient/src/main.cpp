// Capítulo 42, proyecto 42b: relé que obedece órdenes por MQTT.
// Cliente espMqttClient 1.7.3 con su tarea interna (no hace falta
// llamar a loop). Sesión persistente: las órdenes QoS 1 que lleguen
// con la placa desconectada se entregan al volver.
#include <Arduino.h>
#include <WiFi.h>
#include <espMqttClient.h>
#if __has_include("secretos.h")
#include "secretos.h"
#else
#include "secretos.ejemplo.h"
#endif
#include "red.h"

// Pin del módulo de relé (activo a nivel alto, con transistor).
#if CONFIG_IDF_TARGET_ESP32
constexpr int PIN_RELE = 26;
#elif CONFIG_IDF_TARGET_ESP32S2
constexpr int PIN_RELE = 18;
#else
constexpr int PIN_RELE = 4;     // S3, C3 y C6: no es de arranque
#endif

espMqttClient mqtt;             // tarea propia, prioridad 1
String base, temaSet, temaEstado, temaDisp, idCliente;
volatile bool releEncendido = false;
volatile bool publicarEstado = false;
volatile bool desconectado = true;
uint32_t ultimoIntento = 0;

void alConectar(bool sesionPresente) {
  Serial.printf("MQTT: conectado (sesión %s)\n",
                sesionPresente ? "recuperada" : "nueva");
  desconectado = false;
  // Con sesión recuperada el broker ya recuerda la suscripción.
  if (!sesionPresente) {
    mqtt.subscribe(temaSet.c_str(), 1);
  }
  mqtt.publish(temaDisp.c_str(), 1, true, "online");
  publicarEstado = true;
}

void alDesconectar(espMqttClientTypes::DisconnectReason motivo) {
  Serial.printf("MQTT: desconectado (%s)\n",
                espMqttClientTypes::disconnectReasonToString(motivo));
  desconectado = true;
}

// Llega en la tarea del cliente: solo se cambia el relé y se avisa.
void alRecibir(const espMqttClientTypes::MessageProperties& props,
               const char* tema, const uint8_t* datos, size_t largo,
               size_t indice, size_t total) {
  if (indice + largo != total || total > 8) {
    return;                       // trozos o cargas que no son órdenes
  }
  char orden[9] = {0};
  memcpy(orden, datos, largo);
  if (strcasecmp(orden, "ON") == 0) {
    releEncendido = true;
  } else if (strcasecmp(orden, "OFF") == 0) {
    releEncendido = false;
  } else if (strcasecmp(orden, "TOGGLE") == 0) {
    releEncendido = !releEncendido;
  } else {
    return;
  }
  digitalWrite(PIN_RELE, releEncendido ? HIGH : LOW);
  Serial.printf("Orden %s (QoS %u, dup %d) -> relé %s\n", orden,
                props.qos, props.dup, releEncendido ? "ON" : "OFF");
  publicarEstado = true;
}

void setup() {
  Serial.begin(115200);
  pinMode(PIN_RELE, OUTPUT);
  digitalWrite(PIN_RELE, LOW);
  red::iniciar(WIFI_SSID, WIFI_CLAVE);
  base = "libro/" + red::idPlaca();
  temaSet = base + "/rele/set";
  temaEstado = base + "/rele";
  temaDisp = base + "/estado";
  idCliente = "rele-" + red::idPlaca();  // fijo: sesión persistente
  mqtt.setServer(MQTT_HOST, MQTT_PUERTO)
      .setClientId(idCliente.c_str())
      .setCleanSession(false)
      .setKeepAlive(15)
      .setWill(temaDisp.c_str(), 1, true, "offline")
      .onConnect(alConectar)
      .onDisconnect(alDesconectar)
      .onMessage(alRecibir);
  if (strlen(MQTT_USUARIO) > 0) {
    mqtt.setCredentials(MQTT_USUARIO, MQTT_CLAVE);
  }
  Serial.printf("Relé en GPIO%d, órdenes en %s\n", PIN_RELE,
                temaSet.c_str());
}

void loop() {
  bool wifi = red::mantener();
  if (wifi && desconectado && millis() - ultimoIntento > 5000) {
    ultimoIntento = millis();
    mqtt.connect();               // no bloquea: avisa en alConectar
  }
  if (publicarEstado && !desconectado) {
    publicarEstado = false;
    mqtt.publish(temaEstado.c_str(), 1, true,
                 releEncendido ? "ON" : "OFF");
  }
  delay(10);                      // cede la CPU; nada más que hacer
}
