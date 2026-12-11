// Capítulo 53a — Ethernet en una placa con Ethernet integrada.
// El mismo programa vale para la WT32-ETH01, la Olimex ESP32-POE y la
// LilyGO T-ETH-Lite: ETH.begin() sin parámetros toma el PHY y sus
// pines de pins_arduino.h de la variante de cada placa.
// Muestra los eventos de la red, IP por DHCP o fija, una consulta DNS,
// el nombre .local por mDNS y la hora por NTP.
#include <Arduino.h>
#include <ESPmDNS.h>
#include <ETH.h>
#include <time.h>

#ifndef ETH_PHY_TYPE   // sin esto, ETH.begin() devolvería false
#error "La variante de la placa no define el PHY (ETH_PHY_TYPE)"
#endif

constexpr char NOMBRE[] = "esp-cable";   // esp-cable.local
constexpr bool IP_FIJA = false;          // true: usa la de abajo
const IPAddress IP(192, 168, 1, 60), PUERTA(192, 168, 1, 1);
const IPAddress MASCARA(255, 255, 255, 0), DNS1(1, 1, 1, 1);
constexpr char ZONA[] = "CET-1CEST,M3.5.0,M10.5.0/3";  // Península

volatile bool conIP = false, nuevaIP = false;
uint32_t tArranque = 0, tEnlace = 0, tIP = 0;

void alEvento(arduino_event_id_t ev, arduino_event_info_t) {
  switch (ev) {
    case ARDUINO_EVENT_ETH_START:
      ETH.setHostname(NOMBRE);
      Serial.println("ETH arrancado");
      break;
    case ARDUINO_EVENT_ETH_CONNECTED:
      tEnlace = millis();
      Serial.printf("Enlace arriba: %u Mbit/s, %s\n", ETH.linkSpeed(),
                    ETH.fullDuplex() ? "dúplex" : "semidúplex");
      break;
    case ARDUINO_EVENT_ETH_GOT_IP:
      tIP = millis();
      conIP = nuevaIP = true;
      break;
    case ARDUINO_EVENT_ETH_LOST_IP:
    case ARDUINO_EVENT_ETH_DISCONNECTED:
      conIP = false;
      Serial.println("Enlace o IP perdidos");
      break;
    default:
      break;
  }
}

void alTenerIP() {
  Serial.printf("IP %s  máscara %s  puerta %s  DNS %s\n",
                ETH.localIP().toString().c_str(),
                ETH.subnetMask().toString().c_str(),
                ETH.gatewayIP().toString().c_str(),
                ETH.dnsIP().toString().c_str());
  Serial.printf("MAC %s  enlace en %lu ms, IP en %lu ms\n",
                ETH.macAddress().c_str(),
                (unsigned long)(tEnlace - tArranque),
                (unsigned long)(tIP - tArranque));
  IPAddress ip;
  const uint32_t t0 = millis();
  if (Network.hostByName("pool.ntp.org", ip))
    Serial.printf("DNS: pool.ntp.org = %s (%lu ms)\n",
                  ip.toString().c_str(),
                  (unsigned long)(millis() - t0));
  if (MDNS.begin(NOMBRE)) {
    MDNS.addService("http", "tcp", 80);  // lo anuncia; 53b lo sirve
    Serial.printf("mDNS: %s.local\n", NOMBRE);
  }
  configTzTime(ZONA, "pool.ntp.org");    // SNTP en segundo plano
}

void setup() {
  Serial.begin(115200);
  tArranque = millis();
  Network.onEvent(alEvento);
  if (!ETH.begin()) {                    // PHY y pines de la variante
    Serial.println("ETH.begin falló: ¿placa o variante equivocada?");
    return;
  }
  if (IP_FIJA) ETH.config(IP, PUERTA, MASCARA, DNS1);
}

void loop() {
  static uint32_t ultimo = 0;
  if (nuevaIP) {
    nuevaIP = false;
    alTenerIP();
  }
  if (conIP && millis() - ultimo >= 10000) {
    ultimo = millis();
    struct tm t;
    if (getLocalTime(&t, 0)) {           // 0 ms: no bloquea
      char txt[32];
      strftime(txt, sizeof txt, "%Y-%m-%d %H:%M:%S", &t);
      Serial.printf("Hora: %s  IP %s\n", txt,
                    ETH.localIP().toString().c_str());
    } else {
      Serial.println("Hora: esperando a NTP");
    }
  }
}
