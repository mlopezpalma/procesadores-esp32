/* Habitación simulada: el mismo modelo que 37b-termostato/main.cpp */
#pragma once
#include <stdbool.h>

static float t_sala = 18.0f;
static void simular_sala(float dt, bool calentando) {
  const float t_eq = 12.0f + (calentando ? 25.0f : 0.0f);
  t_sala += (t_eq - t_sala) * dt / 600.0f;
}
