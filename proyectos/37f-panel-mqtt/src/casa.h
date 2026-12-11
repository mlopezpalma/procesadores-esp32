// Dispositivos del panel y su traducción a temas MQTT.
#pragma once
#include <Arduino.h>

constexpr int N_INTERRUPTORES = 3;
// Se publica "ON"/"OFF" en <tema>/set y el aparato responde con su
// estado en <tema>/estado (con retain).
constexpr const char* TEMA_INT[N_INTERRUPTORES] = {
    "casa/salon/luz", "casa/cocina/luz", "casa/jardin/riego"};
constexpr const char* NOMBRE_INT[N_INTERRUPTORES] = {
    "Luz salon", "Luz cocina", "Riego"};
constexpr const char* TEMA_TEMP = "casa/salon/temperatura";

// Lo que llega de la red a la interfaz (por una cola)
struct Mensaje {
  int8_t interruptor;     // 0–2, o −1 si es temperatura
  bool encendido;
  float valor;
};
