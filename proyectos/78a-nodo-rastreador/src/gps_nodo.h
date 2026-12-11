// El GPS del nodo: arrancarlo, esperar un fijo con límite de tiempo y
// dejarlo en reserva (UBX-RXM-PMREQ) para que el siguiente arranque
// sea en caliente. SparkFun u-blox GNSS v2 (la v3 no admite el M8).
#pragma once
#include <Arduino.h>

struct Fijo {
  bool valido = false;
  double lat = 0, lon = 0;     // grados
  float altM = 0, velKmh = 0;
  int sats = 0;
  uint32_t msHastaFijo = 0;    // lo que ha tardado
};

bool iniciarGps();
Fijo esperarFijo(uint32_t limiteMs);
void reservaGps(uint32_t ms);  // reserva por software durante ms
