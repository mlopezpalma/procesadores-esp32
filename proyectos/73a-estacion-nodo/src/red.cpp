// Red de la estación 73a. Conectar es lo que más gasta después del
// SCD41: se guarda en la RTC el canal y el BSSID del punto de acceso
// y, si se quiere, se usa IP fija. Así WiFi.begin() no barre los
// 13 canales ni espera al DHCP. Si el punto de acceso cambió, se
// borra lo guardado y se conecta de la forma normal.
#include "red.h"
#include <atomic>
#include <WiFi.h>
#include <espMqttClient.h>

#include "config.h"
#include "rtc.h"
#if __has_include("secretos.h")
#include "secretos.h"
#else
#include "secretos.ejemplo.h"
#endif

static espMqttClient mqtt;
static volatile bool mqttListo = false;
static std::atomic<int> pendientes{0};  // dos tareas lo tocan

String red::idPlaca() {
  uint8_t mac[6];
  WiFi.macAddress(mac);
  char id[7];
  snprintf(id, sizeof id, "%02x%02x%02x", mac[3], mac[4], mac[5]);
  return String(id);
}

static bool esperarWifi(uint32_t plazoMs) {
  const uint32_t t0 = millis();
  while (WiFi.status() != WL_CONNECTED) {
    if (millis() - t0 > plazoMs) return false;
    delay(5);
  }
  return true;
}

static bool conectarWifi(uint32_t plazoMs) {
  WiFi.persistent(false);              // no escribe en la flash
  WiFi.mode(WIFI_STA);
  if (strlen(IP_FIJA) > 0) {           // sin DHCP: ahorra tiempo
    IPAddress ip, puerta, mascara;
    ip.fromString(IP_FIJA);
    puerta.fromString(IP_PUERTA);
    mascara.fromString(IP_MASCARA);
    WiFi.config(ip, puerta, mascara, puerta);
  }
  if (rtc.wifiGuardada) {              // canal y BSSID conocidos
    WiFi.begin(WIFI_SSID, WIFI_CLAVE, rtc.canal, rtc.bssid);
    if (esperarWifi(plazoMs / 2)) return true;
    rtc.wifiGuardada = false;          // el AP cambió: se olvida
    WiFi.disconnect();
  }
  WiFi.begin(WIFI_SSID, WIFI_CLAVE);
  if (!esperarWifi(plazoMs)) return false;
  rtc.canal = WiFi.channel();
  memcpy(rtc.bssid, WiFi.BSSID(), 6);
  rtc.wifiGuardada = true;
  return true;
}

bool red::conectar(uint32_t plazoMs) {
  if (strlen(WIFI_SSID) == 0 || !conectarWifi(plazoMs)) return false;
  static String id = "meteo-" + idPlaca();
  mqtt.setServer(MQTT_HOST, MQTT_PUERTO)
      .setClientId(id.c_str())
      .setCleanSession(true)
      .onConnect([](bool) { mqttListo = true; })
      .onPublish([](uint16_t) { pendientes--; });
  if (strlen(MQTT_USUARIO) > 0)
    mqtt.setCredentials(MQTT_USUARIO, MQTT_CLAVE);
  mqtt.connect();
  const uint32_t t0 = millis();
  while (!mqttListo && millis() - t0 < PLAZO_MQTT_MS) delay(5);
  return mqttListo;
}

bool red::publicar(const String& tema, const String& carga) {
  // QoS 1 y retenido: Home Assistant y Telegraf lo reciben aunque
  // arranquen después; el PUBACK dice que el broker lo tiene.
  pendientes++;                       // antes: el PUBACK puede
  if (mqtt.publish(tema.c_str(), 1, true, carga.c_str()) != 0)
    return true;                      // llegar en otra tarea
  pendientes--;
  return false;
}

bool red::esperarConfirmaciones(uint32_t plazoMs) {
  const uint32_t t0 = millis();
  while (pendientes > 0 && millis() - t0 < plazoMs) delay(5);
  return pendientes <= 0;
}

int red::rssi() { return WiFi.RSSI(); }

void red::apagar() {
  if (mqttListo) mqtt.disconnect();
  WiFi.disconnect(true);
  WiFi.mode(WIFI_OFF);
}
