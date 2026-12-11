// ordenes_libro.h — la placa vuelve a validar cada orden que le llega
// por MQTT desde la pasarela (capítulo 71, proyecto 71f).
// La pasarela ya valida lo que propone el modelo; esta segunda
// comprobación protege el relé y la luz si la pasarela falla, si
// alguien publica a mano en el tema o si el broker está abierto.
// No depende de Arduino: las pruebas la compilan con g++.
#pragma once
#include <stdint.h>
#include <string.h>

namespace ordenes {

enum class Tipo { LUZ, RELE, ESTADO };

struct Orden {
  Tipo tipo;
  int valor;
  uint32_t id;
};

constexpr uint32_t RELE_MIN_MS = 2000;  // conmutaciones del relé

// Lista blanca: nombre, valor mínimo y máximo.
struct Permitida {
  const char* nombre;
  Tipo tipo;
  long minimo, maximo;
};
constexpr Permitida LISTA[] = {
    {"luz", Tipo::LUZ, 0, 100},      // brillo en %
    {"rele", Tipo::RELE, 0, 1},      // apagado o encendido
    {"estado", Tipo::ESTADO, 0, 0},  // pedir el estado
};

// Devuelve nullptr si la orden vale (y la deja en «o») o el motivo.
inline const char* validar(const char* nombre, long valor, long id,
                           Orden& o) {
  if (nombre == nullptr) return "falta la orden";
  if (id < 0) return "id no válido";
  for (const Permitida& p : LISTA) {
    if (strcmp(nombre, p.nombre) != 0) continue;
    if (valor < p.minimo || valor > p.maximo) return "fuera de rango";
    o = {p.tipo, int(valor), uint32_t(id)};
    return nullptr;
  }
  return "orden no permitida";
}

// Guardián: descarta repeticiones (QoS 1 puede entregar dos veces la
// misma orden) y no deja conmutar el relé más de una vez cada
// RELE_MIN_MS, aunque se lo pidan.
class Guardian {
 public:
  const char* admitir(const Orden& o, uint32_t ahora_ms) {
    if (hay_id_ && o.id == ultimo_id_) return "orden repetida";
    if (o.tipo == Tipo::RELE && hay_rele_ &&
        ahora_ms - ultimo_rele_ms_ < RELE_MIN_MS)
      return "relé: demasiado pronto";
    hay_id_ = true;
    ultimo_id_ = o.id;
    if (o.tipo == Tipo::RELE) {
      hay_rele_ = true;
      ultimo_rele_ms_ = ahora_ms;
    }
    return nullptr;
  }

 private:
  bool hay_id_ = false, hay_rele_ = false;
  uint32_t ultimo_id_ = 0, ultimo_rele_ms_ = 0;
};

}  // namespace ordenes
