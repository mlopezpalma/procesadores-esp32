// Descubrimiento de Home Assistant de la estación 73a.
#pragma once
#include <Arduino.h>

namespace ha {
String tema(const String& placa);
String carga(const String& placa);   // JSON «por dispositivo»
}  // namespace ha
