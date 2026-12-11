// Modo AP+STA: la placa se une a la red de casa (estación) y a la
// vez crea su propia red (punto de acceso) con una página de estado.
#include <Arduino.h>
#include <WiFi.h>
#include <WebServer.h>
#if __has_include("secretos.h")
#include "secretos.h"
#else
#include "secretos.ejemplo.h"
#endif

const IPAddress IP_AP(192, 168, 4, 1);     // la placa en su red
const IPAddress MASCARA_AP(255, 255, 255, 0);
WebServer web(80);
char nombreAP[24];

void paginaEstado() {
  String h = "<!doctype html><meta charset=utf-8>"
             "<meta name=viewport content='width=device-width'>"
             "<h1>Estado</h1><pre>";
  h += "AP:  " + String(nombreAP) + "  " + WiFi.softAPIP().toString();
  h += "  canal " + String(WiFi.channel());
  h += "  clientes " + String(WiFi.softAPgetStationNum()) + "\n";
  h += "STA: " + WiFi.SSID() + "  ";
  h += WiFi.isConnected() ? WiFi.localIP().toString() : "sin conexión";
  h += "  RSSI " + String(WiFi.RSSI()) + " dBm\n</pre>";
  web.send(200, "text/html", h);
}

void alEvento(arduino_event_id_t ev, arduino_event_info_t info) {
  if (ev == ARDUINO_EVENT_WIFI_AP_STACONNECTED) {
    Serial.println("AP: se ha unido un cliente");
  } else if (ev == ARDUINO_EVENT_WIFI_AP_STAIPASSIGNED) {
    Serial.printf("AP: cliente con IP %s\n",
                  IPAddress(info.wifi_ap_staipassigned.ip.addr)
                      .toString().c_str());
  } else if (ev == ARDUINO_EVENT_WIFI_STA_GOT_IP) {
    // El AP pasa al canal de la estación: una sola radio, un canal.
    Serial.printf("STA: IP %s, canal %d\n",
                  WiFi.localIP().toString().c_str(), WiFi.channel());
  } else if (ev == ARDUINO_EVENT_WIFI_STA_DISCONNECTED) {
    Serial.println("STA: desconectada (reintenta sola)");
  }
}

void setup() {
  Serial.begin(115200);
  delay(1000);
  snprintf(nombreAP, sizeof nombreAP, "placa-%04X",
           (uint16_t)(ESP.getEfuseMac() >> 32));
  WiFi.onEvent(alEvento);
  WiFi.mode(WIFI_AP_STA);
  WiFi.softAPConfig(IP_AP, IP_AP, MASCARA_AP);
  WiFi.softAP(nombreAP, AP_CLAVE, 6, 0, 4);  // canal 6, 4 clientes
  WiFi.setAutoReconnect(true);
  WiFi.begin(WIFI_SSID, WIFI_CLAVE);
  web.on("/", paginaEstado);
  web.begin();
  Serial.printf("AP %s en http://%s\n", nombreAP,
                WiFi.softAPIP().toString().c_str());
}

void loop() {
  web.handleClient();
}
