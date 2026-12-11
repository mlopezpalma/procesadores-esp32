// Panel de tinta electrónica de la estación 73a.
#pragma once
#include "sensores.h"

namespace pantalla {
void soltar();                          // al despertar
void mostrar(const Lectura& l, bool enviado);
void dormir();                          // antes del deep sleep
}  // namespace pantalla
