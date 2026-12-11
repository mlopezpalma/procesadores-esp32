// radio.h — envío de un evento por ESP-NOW con ACK, buscando el canal
// de la pasarela la primera vez (como el sensor 44d).
#pragma once
#include <stddef.h>
#include <stdint.h>

namespace radio {
// true si la pasarela dio el ACK MAC. «canal» vive en la memoria RTC:
// 0 = desconocido, y la función lo actualiza.
bool enviar(const uint8_t* datos, size_t n, uint8_t& canal);
}
