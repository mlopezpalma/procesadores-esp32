// pasarela.h — la lógica de la pasarela 77b, sin Arduino: se prueba
// en el PC contra python/registrador/pasarela.py.
//   - Repetidos: si el ACK del nodo se pierde, el nodo reenvía el
//     mismo evento (misma secuencia); se publica una sola vez.
//   - Perdidos: un salto en la secuencia cuenta los que no llegaron.
//   - Silencio: un nodo que no da señales en limiteMs se marca «sin
//     noticias» una vez (los latidos llegan cada hora).
#pragma once
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include "evento.h"

namespace registrador {

constexpr int MAX_NODOS = 16;

struct Nodo {
  uint8_t mac[6];
  uint32_t secuencia;     // última recibida
  uint32_t ultimoMs;      // cuándo se le oyó por última vez
  uint32_t recibidos, perdidos, repetidos;
  bool callado;           // ya se avisó de su silencio
};

enum Resultado { NUEVO, REPETIDO, LLENA, MALO };

class Tabla {
 public:
  // Clasifica un evento recibido; en «n» deja el nodo (o nullptr).
  Resultado recibir(const uint8_t* mac, const uint8_t* d, int largo,
                    uint32_t ahora, Nodo** n) {
    *n = nullptr;
    if (largo != int(sizeof(Evento)) || d[0] != EVENTO_TIPO ||
        d[1] != EVENTO_VERSION)
      return MALO;
    Evento e;
    memcpy(&e, d, sizeof e);
    Nodo* x = buscar(mac);
    if (!x) {
      if (usados_ == MAX_NODOS) return LLENA;
      x = &nodos_[usados_++];
      memset(x, 0, sizeof *x);
      memcpy(x->mac, mac, 6);
      x->secuencia = e.secuencia - 1;   // el primero no cuenta huecos
    }
    *n = x;
    x->ultimoMs = ahora;
    x->callado = false;
    if (e.secuencia == x->secuencia) {
      x->repetidos++;
      return REPETIDO;
    }
    if (e.secuencia > x->secuencia + 1)
      x->perdidos += e.secuencia - x->secuencia - 1;
    // secuencia menor: el nodo se reinició (pila nueva); se acepta
    x->secuencia = e.secuencia;
    x->recibidos++;
    return NUEVO;
  }

  // Siguiente nodo que acaba de pasar limiteMs sin dar señales.
  Nodo* callado(uint32_t ahora, uint32_t limiteMs) {
    for (int i = 0; i < usados_; i++) {
      Nodo& x = nodos_[i];
      if (!x.callado && ahora - x.ultimoMs > limiteMs) {
        x.callado = true;
        return &x;
      }
    }
    return nullptr;
  }

  int usados() const { return usados_; }

 private:
  Nodo* buscar(const uint8_t* mac) {
    for (int i = 0; i < usados_; i++)
      if (!memcmp(nodos_[i].mac, mac, 6)) return &nodos_[i];
    return nullptr;
  }
  Nodo nodos_[MAX_NODOS];
  int usados_ = 0;
};

inline void nombreNodo(const uint8_t* mac, char* b) {   // 13 bytes
  snprintf(b, 13, "%02x%02x%02x%02x%02x%02x", mac[0], mac[1], mac[2],
           mac[3], mac[4], mac[5]);
}

inline const char* nombreClase(uint8_t c) {
  return c == ANOMALIA ? "anomalia" : c == NORMAL ? "normal" : "latido";
}

// El JSON que se publica en libro/registrador/<nodo>/evento.
inline int jsonEvento(char* b, size_t n, const Evento& e, int rssi,
                      const Nodo& x) {
  return snprintf(
      b, n,
      "{\"clase\":\"%s\",\"motivo\":%u,\"n\":%lu,\"desp\":%lu,"
      "\"error\":%.2f,\"rms_mg\":%u,\"bat_mv\":%u,\"activo_ms\":%u,"
      "\"rssi\":%d,\"perdidos\":%lu}",
      nombreClase(e.clase), e.motivo, (unsigned long)e.secuencia,
      (unsigned long)e.despertares, e.errorCent / 100.0, e.rmsMg,
      e.bateriaMv, e.activoMs, rssi, (unsigned long)x.perdidos);
}

}  // namespace registrador
