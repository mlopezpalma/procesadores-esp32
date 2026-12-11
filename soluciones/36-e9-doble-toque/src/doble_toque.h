// Ejercicio 36.9 — Doble toque sobre el reconocedor de gestos.h:
// dos TOQUE separados menos de DOBLE_MS dan DOBLE en el segundo.
// Mismo algoritmo que doble_toque() en python/tactil/gestos.py.
#pragma once
#include "gestos.h"

constexpr uint32_t DOBLE_MS = 300;
constexpr uint8_t DOBLE = 8;          // nuevo evento, tras ABAJO

struct DobleToque {
  Gestos g;
  bool hayPrevio = false;
  uint32_t tPrevio = 0;

  uint8_t actualizar(uint32_t t, bool toca, int x, int y) {
    const Gesto e = g.actualizar(t, toca, x, y);
    if (e != TOQUE) return e;
    if (hayPrevio && t - tPrevio < DOBLE_MS) {
      hayPrevio = false;              // el tercero empieza de nuevo
      return DOBLE;
    }
    hayPrevio = true;
    tPrevio = t;
    return TOQUE;
  }
};
