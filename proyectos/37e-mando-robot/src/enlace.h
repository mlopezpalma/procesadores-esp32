// Enlace con el robot. Aquí es SIMULADO: un robot diferencial
// (modelo de uniciclo) corre en el núcleo 0. Para el robot real se
// sustituye por una característica BLE (capítulo de BLE) que
// recibe la misma trama de texto "V,<v>,<w>\n".
#pragma once
#include <Arduino.h>

struct Orden { float v, w; };          // m/s y rad/s
struct Pose { float x, y, theta; };    // m, m y rad

void enlaceIniciar();
void enlaceEnviar(const Orden& o);     // desde la interfaz
bool enlaceRecibir(Pose& p);           // telemetría, si hay nueva
