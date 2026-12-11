// El ESP32 como router: estación en la red de casa y punto de acceso
// propio (192.168.4.0/24) con NAPT, que traduce las direcciones de
// los clientes a la IP de la estación. API del núcleo 3.3.13:
// WiFi.AP.enableNAPT(true) (WiFiAP.h; CONFIG_LWIP_IPV4_NAPT=1).
#include <Arduino.h>
#include <WiFi.h>
#if __has_include("secretos.h")
#include "secretos.h"
#else
#include "secretos.ejemplo.h"
#endif

const IPAddress IP_AP(192, 168, 4, 1);
const IPAddress MASCARA(255, 255, 255, 0);
const IPAddress PRIMERA_IP(192, 168, 4, 2);   // inicio del DHCP
const IPAddress DNS_AP(1, 1, 1, 1);           // DNS que se reparte
constexpr const char* SSID_AP = "placa-router";

void alEvento(arduino_event_id_t ev, arduino_event_info_t info) {
  switch (ev) {
    case ARDUINO_EVENT_WIFI_STA_GOT_IP:
      Serial.printf("STA: IP %s, canal %d; NAPT activo\n",
                    WiFi.localIP().toString().c_str(), WiFi.channel());
      WiFi.AP.enableNAPT(true);     // solo con salida a Internet
      break;
    case ARDUINO_EVENT_WIFI_STA_LOST_IP:
    case ARDUINO_EVENT_WIFI_STA_DISCONNECTED:
      WiFi.AP.enableNAPT(false);
      Serial.println("STA: sin conexión; NAPT parado");
      break;
    case ARDUINO_EVENT_WIFI_AP_STAIPASSIGNED:
      Serial.printf("AP: cliente %s\n",
                    IPAddress(info.wifi_ap_staipassigned.ip.addr)
                        .toString().c_str());
      break;
    default:
      break;
  }
}

void setup() {
  Serial.begin(115200);
  delay(1000);
  Network.onEvent(alEvento);
  WiFi.AP.begin();
  WiFi.AP.config(IP_AP, IP_AP, MASCARA, PRIMERA_IP, DNS_AP);
  WiFi.AP.create(SSID_AP, AP_CLAVE);
  if (!WiFi.AP.waitStatusBits(ESP_NETIF_STARTED_BIT, 1000)) {
    Serial.println("no arranca el AP");
    return;
  }
  WiFi.setAutoReconnect(true);
  WiFi.begin(WIFI_SSID, WIFI_CLAVE);
  Serial.printf("AP %s en %s\n", SSID_AP, IP_AP.toString().c_str());
}

void loop() {
  static uint32_t ultimo = 0;
  if (millis() - ultimo > 10000) {
    ultimo = millis();
    Serial.printf("clientes: %u  RSSI STA: %d dBm\n",
                  WiFi.AP.stationCount(), WiFi.RSSI());
  }
}
