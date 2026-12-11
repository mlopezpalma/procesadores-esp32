// Capítulo 55d — De Modbus RTU a MQTT, con Home Assistant.
// Lee un SDM120 por RS-485 cada 10 s (ModbusMaster, función 04) y
// publica un JSON con las cinco medidas en libro/sdm120/<id>/estado.
// Al conectar anuncia cada medida a Home Assistant por descubrimiento
// MQTT (homeassistant/sensor/<id>_<medida>/config, retenido). La red
// es el cable de la WT32-ETH01 o de la Olimex ESP32-POE.
#include <Arduino.h>
#include <ArduinoJson.h>
#include <ETH.h>
#include <ModbusMaster.h>
#include <espMqttClient.h>
#if __has_include("secretos.h")
#include "secretos.h"
#else
#include "secretos.ejemplo.h"
#endif

#if defined(ARDUINO_WT32_ETH01)
constexpr int PIN_RX = 5, PIN_TX = 17, PIN_DE = 33;   // como en 55c
#else
constexpr int PIN_RX = 36, PIN_TX = 4, PIN_DE = 33;
#endif

struct Medida {
  const char *clave, *unidad, *clase, *estado;
  uint16_t registro;                     // SDM120, función 04
};
const Medida MEDIDAS[] = {
    {"tension", "V", "voltage", "measurement", 0x0000},
    {"corriente", "A", "current", "measurement", 0x0006},
    {"potencia", "W", "power", "measurement", 0x000C},
    {"frecuencia", "Hz", "frequency", "measurement", 0x0046},
    {"energia", "kWh", "energy", "total_increasing", 0x0048},
};
constexpr int N = sizeof MEDIDAS / sizeof MEDIDAS[0];

ModbusMaster sdm;
espMqttClient mqtt;
String id, temaEstado;
volatile bool conIP = false, conectado = false, anunciar = false;

void anunciarHA() {
  for (const Medida& m : MEDIDAS) {
    JsonDocument d;
    d["name"] = m.clave;
    d["unique_id"] = id + "_" + m.clave;
    d["state_topic"] = temaEstado;
    d["value_template"] = String("{{ value_json.") + m.clave + " }}";
    d["unit_of_measurement"] = m.unidad;
    d["device_class"] = m.clase;
    d["state_class"] = m.estado;
    d["device"]["identifiers"].add(id);
    d["device"]["name"] = "SDM120 " + id;
    d["device"]["model"] = "SDM120 por Modbus RTU";
    String carga, tema = "homeassistant/sensor/" + id + "_" +
                         m.clave + "/config";
    serializeJson(d, carga);
    mqtt.publish(tema.c_str(), 1, true, carga.c_str());
  }
}

bool leer(uint16_t reg, float& v) {
  if (sdm.readInputRegisters(reg, 2) != sdm.ku8MBSuccess) return false;
  const uint32_t u = uint32_t(sdm.getResponseBuffer(0)) << 16 |
                     sdm.getResponseBuffer(1);
  memcpy(&v, &u, sizeof v);
  return true;
}

void setup() {
  Serial.begin(115200);
  Serial1.begin(2400, SERIAL_8N1, PIN_RX, PIN_TX);  // SDM120 de fábrica
  Serial1.setPins(-1, -1, -1, PIN_DE);
  Serial1.setMode(UART_MODE_RS485_HALF_DUPLEX);
  sdm.begin(1, Serial1);                 // dirección 1 de fábrica
  Network.onEvent([](arduino_event_id_t ev, arduino_event_info_t) {
    if (ev == ARDUINO_EVENT_ETH_GOT_IP) conIP = true;
    if (ev == ARDUINO_EVENT_ETH_DISCONNECTED) conIP = false;
  });
  ETH.begin();
  char txt[16];                          // id con la MAC de fábrica
  snprintf(txt, sizeof txt, "sdm120_%06lx",
           (unsigned long)(ESP.getEfuseMac() >> 24) & 0xFFFFFF);
  id = txt;
  temaEstado = "libro/sdm120/" + id + "/estado";
  mqtt.setServer(MQTT_HOST, MQTT_PUERTO)
      .setClientId(id.c_str())
      .onConnect([](bool) { conectado = anunciar = true; })
      .onDisconnect([](espMqttClientTypes::DisconnectReason) {
        conectado = false;
      });
  if (strlen(MQTT_USUARIO))
    mqtt.setCredentials(MQTT_USUARIO, MQTT_CLAVE);
}

void loop() {
  static uint32_t ultimo = 0, intento = 0;
  if (conIP && !conectado && millis() - intento > 5000) {
    intento = millis();
    mqtt.connect();
  }
  if (anunciar) {
    anunciar = false;
    anunciarHA();
  }
  if (!conectado || millis() - ultimo < 10000) return;
  ultimo = millis();
  JsonDocument d;
  for (const Medida& m : MEDIDAS) {
    float v;
    if (leer(m.registro, v)) d[m.clave] = serialized(String(v, 3));
  }
  if (d.size() == 0) {                   // el medidor no contesta
    Serial.println("SDM120 sin respuesta");
    return;
  }
  String carga;
  serializeJson(d, carga);
  mqtt.publish(temaEstado.c_str(), 0, false, carga.c_str());
  Serial.println(carga);
}
