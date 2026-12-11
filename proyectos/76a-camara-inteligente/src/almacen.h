// almacen.h — fotos en JPEG: a la microSD, a MQTT y a la web.
#pragma once
#include <Arduino.h>

namespace almacen {
bool iniciar();          // monta la tarjeta y arranca la tarea
// Copia la última foto en un búfer nuevo (en PSRAM) que el llamante
// libera con free(); devuelve su tamaño, o 0 si aún no hay.
size_t copiarUltima(uint8_t** jpg);
}  // namespace almacen
