// avisos.h — WiFi, MQTT, Home Assistant, interruptor y LED.
#pragma once
#include <Arduino.h>

namespace avisos {
void iniciar();          // arranca la tarea de red en el núcleo 0
// Publica una foto (QoS 1, sin retener); false si no hay conexión.
bool publicarFoto(const uint8_t* jpg, size_t largo);
}  // namespace avisos
