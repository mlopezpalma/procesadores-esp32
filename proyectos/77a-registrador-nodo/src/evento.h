// evento.h — los 20 bytes que el nodo 77a envía a la pasarela 77b.
// La misma estructura está en python/registrador/evento.py; la prueba
// la compila con g++ y compara byte a byte.
#pragma once
#include <stdint.h>

namespace registrador {

enum Clase : uint8_t { LATIDO = 0, ANOMALIA = 1, NORMAL = 2 };
enum Motivo : uint8_t { ESPECTRO = 1, NIVEL = 2 };

struct __attribute__((packed)) Evento {
  uint8_t tipo;          // 0x52 ('R'): un evento del registrador
  uint8_t version;       // 1
  uint8_t clase;         // Clase
  uint8_t motivo;        // bits de Motivo (0 en latidos y normales)
  uint32_t secuencia;    // sube con cada evento nuevo, no al reenviar
  uint32_t despertares;  // ciclos desde que se puso la pila
  uint16_t errorCent;    // peor error de reconstrucción × 100
  uint16_t rmsMg;        // peor valor eficaz, en mg
  uint16_t bateriaMv;    // tensión de la batería (0 = sin medir)
  uint16_t activoMs;     // tiempo despierto en el ciclo anterior
};
static_assert(sizeof(Evento) == 20, "sin relleno: 20 bytes");
constexpr uint8_t EVENTO_TIPO = 0x52, EVENTO_VERSION = 1;

}  // namespace registrador
