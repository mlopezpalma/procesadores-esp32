// Capítulo 53c — Ethernet y WiFi a la vez, con MQTT por la que vaya.
// Las dos interfaces están activas. La ruta por defecto (por donde
// salen las conexiones nuevas) es el cable mientras tenga IP; si se
// desenchufa, pasa a WiFi, y vuelve al cable cuando regresa. Cada
// cambio se publica por MQTT y se mide el tiempo sin red.
#include <Arduino.h>
#include <ETH.h>
#include <WiFi.h>
#include <espMqttClient.h>
#if __has_include("secretos.h")
#include "secretos.h"
#else
#include "secretos.ejemplo.h"
#endif

#ifndef ETH_PHY_TYPE
#error "La variante de la placa no define el PHY (ETH_PHY_TYPE)"
#endif

espMqttClient mqtt;
volatile bool ethIP = false, wifiIP = false;
volatile bool conectado = false, cambio = true;
uint32_t ultimoIntento = 0, ultimaPub = 0, tCaida = 0;
const char* activa = "ninguna";

void alEvento(arduino_event_id_t ev, arduino_event_info_t) {
  switch (ev) {
    case ARDUINO_EVENT_ETH_START: ETH.setHostname("esp-doble"); break;
    case ARDUINO_EVENT_ETH_GOT_IP: ethIP = true; cambio = true; break;
    case ARDUINO_EVENT_ETH_DISCONNECTED:
    case ARDUINO_EVENT_ETH_LOST_IP:
      if (ethIP) tCaida = millis();
      ethIP = false; cambio = true; break;
    case ARDUINO_EVENT_WIFI_STA_GOT_IP: wifiIP = true; cambio = true;
      break;
    case ARDUINO_EVENT_WIFI_STA_DISCONNECTED:
      wifiIP = false; cambio = true; break;
    default: break;
  }
}

// Elige la ruta por defecto: el cable si tiene IP; si no, el WiFi.
// Las conexiones TCP abiertas por la otra interfaz se cortan, así que
// MQTT se reconecta por la nueva.
void elegirRuta() {
  const char* antes = activa;
  if (ethIP) { ETH.setDefault(); activa = "cable"; }
  else if (wifiIP) { WiFi.STA.setDefault(); activa = "WiFi"; }
  else activa = "ninguna";
  if (antes == activa) return;
  Serial.printf("Ruta por defecto: %s\n", activa);
  mqtt.disconnect(true);
}

void setup() {
  Serial.begin(115200);
  Network.onEvent(alEvento);
  ETH.begin();
  WiFi.mode(WIFI_STA);
  if (strlen(WIFI_SSID)) WiFi.begin(WIFI_SSID, WIFI_CLAVE);
  mqtt.setServer(MQTT_HOST, MQTT_PUERTO)
      .setClientId("esp-doble")
      .setWill("libro/esp-doble/estado", 1, true, "offline")
      .onConnect([](bool) { conectado = true; })
      .onDisconnect([](espMqttClientTypes::DisconnectReason) {
        conectado = false;
      });
  if (strlen(MQTT_USUARIO))
    mqtt.setCredentials(MQTT_USUARIO, MQTT_CLAVE);
}

void loop() {
  if (cambio) {
    cambio = false;
    elegirRuta();
  }
  const bool hayRed = ethIP || wifiIP;
  if (hayRed && !conectado && millis() - ultimoIntento > 2000) {
    ultimoIntento = millis();
    mqtt.connect();
  }
  if (conectado && tCaida) {             // primer mensaje tras el corte
    char m[64];
    snprintf(m, sizeof m, "{\"sin_red_ms\":%lu,\"por\":\"%s\"}",
             (unsigned long)(millis() - tCaida), activa);
    mqtt.publish("libro/esp-doble/conmutacion", 1, false, m);
    Serial.printf("Conmutación: %s\n", m);
    tCaida = 0;
  }
  if (conectado && millis() - ultimaPub >= 5000) {
    ultimaPub = millis();
    char m[96];
    snprintf(m, sizeof m, "{\"por\":\"%s\",\"cable\":%d,\"wifi\":%d,"
             "\"s\":%lu}", activa, (int)ethIP, (int)wifiIP,
             (unsigned long)(millis() / 1000));
    mqtt.publish("libro/esp-doble/estado", 1, true, "online");
    mqtt.publish("libro/esp-doble/red", 0, false, m);
  }
}
