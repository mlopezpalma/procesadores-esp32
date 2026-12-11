// WiFi rápida y MQTT con confirmación para un nodo que duerme.
#pragma once
#include <Arduino.h>

namespace red {
String idPlaca();                    // «a1b2c3», de la MAC
bool conectar(uint32_t plazoMs);     // WiFi y luego MQTT
bool publicar(const String& tema, const String& carga);  // QoS 1
bool esperarConfirmaciones(uint32_t plazoMs);  // todos los PUBACK
int rssi();
void apagar();                       // MQTT, WiFi y radio fuera
}  // namespace red
