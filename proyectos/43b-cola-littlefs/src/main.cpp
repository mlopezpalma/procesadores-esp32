// Capítulo 43, proyecto 43b: cola persistente en LittleFS.
// Mide cada PERIODO_MS y mete la medida en la cola. Con red, envía el
// registro más antiguo con QoS 1 y no envía el siguiente hasta que
// llega su PUBACK: así el orden de llegada es el de medida aunque la
// red se caiga, la placa se reinicie o se vaya la luz.
#include <Arduino.h>
#include <LittleFS.h>
#include <WiFi.h>
#include <espMqttClient.h>
#if __has_include("secretos.h")
#include "secretos.h"
#else
#include "secretos.ejemplo.h"
#endif
#include "cola.h"
#include "red.h"

constexpr uint32_t PERIODO_MS = 2000;     // una medida cada 2 s
constexpr size_t LIMITE_COLA = 64 * 1024; // bytes de LittleFS

espMqttClient mqtt;
Cola cola(LIMITE_COLA);
String temaDatos;
volatile bool conectado = false;
volatile uint16_t idEnVuelo = 0;          // packetId esperando PUBACK
volatile bool confirmado = false;
uint32_t seqEnVuelo = 0, nMedida = 0;
uint32_t ultimaMedida = 0, ultimoIntento = 0, ultimoInforme = 0;

void alPublicar(uint16_t id) {             // PUBACK recibido
  if (id == idEnVuelo) {
    confirmado = true;                     // el archivo, en loop()
  }
}

void setup() {
  Serial.begin(115200);
  if (!LittleFS.begin(true)) {      // true: formatea si hace falta
    Serial.println("LittleFS no arranca");
  }
  cola.begin();
  Serial.printf("Cola: %u pendientes, %u B, %lu registros cortados\n",
                (unsigned)cola.pendientes(), (unsigned)cola.tamano(),
                (unsigned long)cola.truncados());
  red::iniciar(WIFI_SSID, WIFI_CLAVE);
  temaDatos = "libro/" + red::idPlaca() + "/temperatura";
  static String id = "cola-" + red::idPlaca();
  mqtt.setServer(MQTT_HOST, MQTT_PUERTO)
      .setClientId(id.c_str())
      .setKeepAlive(15)
      .onConnect([](bool) { conectado = true; })
      .onDisconnect([](espMqttClientTypes::DisconnectReason) {
        conectado = false;
      })
      .onPublish(alPublicar);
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
  // 1. Medir y guardar siempre, haya red o no.
  if (millis() - ultimaMedida >= PERIODO_MS) {
    ultimaMedida = millis();
    char carga[64];
    snprintf(carga, sizeof carga, "{\"temp\":%.1f,\"n\":%lu}",
             temperatureRead(), (unsigned long)++nMedida);
    cola.meter(temaDatos, carga);
  }
  // 2. Llegó el PUBACK: se borra de la cola (en el archivo).
  if (confirmado) {
    confirmado = false;
    cola.confirmar(seqEnVuelo);
    idEnVuelo = 0;
  }
  // 3. Nada en vuelo y hay red: se envía el más antiguo.
  Cola::Registro r;
  if (conectado && idEnVuelo == 0 && cola.siguiente(r)) {
    uint16_t id = mqtt.publish(r.tema.c_str(), 1, false,
                               r.carga.c_str());
    if (id != 0) {
      seqEnVuelo = r.seq;
      idEnVuelo = id;
    }
  }
  if (millis() - ultimoInforme >= 10000) {
    ultimoInforme = millis();
    Serial.printf("%s | pendientes %u | %u B | descartados %lu\n",
                  conectado ? "conectado" : "SIN RED",
                  (unsigned)cola.pendientes(), (unsigned)cola.tamano(),
                  (unsigned long)cola.descartados());
  }
  delay(5);
}
