// autoprueba.h — la placa se comprueba a sí misma al arrancar.
// Pasa las entradas de prueba que exportó Python por TensorFlow Lite
// Micro y por red_int8, compara byte a byte con la salida que dio
// TFLite en el PC y mide cuánto tarda cada motor por inferencia.
#pragma once
#include <Arduino.h>
#include <esp_timer.h>
#include "red_int8.h"
#include "tensorflow/lite/micro/micro_interpreter.h"

// Cuenta vectores iguales, a una unidad (±1) y distintos.
template <int NS>
static void contar(const int8_t* obtenida, const int8_t (&esperada)[NS],
                   int& iguales, int& unidad, int& malas) {
  int dmax = 0;
  for (int i = 0; i < NS; i++) {
    int d = abs(int(obtenida[i]) - int(esperada[i]));
    if (d > dmax) dmax = d;
  }
  if (dmax == 0)
    iguales++;
  else if (dmax == 1)
    unidad++;
  else
    malas++;
}

template <int NP, int NE, int NS>
void autoprueba(tflite::MicroInterpreter& it, const red_int8::Red& red,
                const int8_t (&ent)[NP][NE],
                const int8_t (&sal)[NP][NS], int8_t* trabajo) {
  int8_t* e = it.input(0)->data.int8;
  const int8_t* s = it.output(0)->data.int8;
  int8_t propia[NS];
  int ig[2] = {0, 0}, un[2] = {0, 0}, ma[2] = {0, 0};
  for (int k = 0; k < NP; k++) {
    memcpy(e, ent[k], NE);
    it.Invoke();
    contar(s, sal[k], ig[0], un[0], ma[0]);
    red_int8::inferir(red, ent[k], propia, trabajo);
    contar(propia, sal[k], ig[1], un[1], ma[1]);
  }
  Serial.printf("Autoprueba con %d entradas exportadas por Python:\n",
                NP);
  Serial.printf("  TFLite Micro: %d iguales, %d a ±1, %d distintas\n",
                ig[0], un[0], ma[0]);
  Serial.printf("  red_int8:     %d iguales, %d a ±1, %d distintas\n",
                ig[1], un[1], ma[1]);
  constexpr int REPETICIONES = 10;
  int64_t t0 = esp_timer_get_time();
  for (int k = 0; k < REPETICIONES; k++) it.Invoke();
  int64_t t1 = esp_timer_get_time();
  for (int k = 0; k < REPETICIONES; k++)
    red_int8::inferir(red, ent[0], propia, trabajo);
  int64_t t2 = esp_timer_get_time();
  Serial.printf(
      "  Tiempo por inferencia: TFLite Micro %lld µs, red_int8 %lld "
      "µs\n",
      (t1 - t0) / REPETICIONES, (t2 - t1) / REPETICIONES);
  Serial.printf("  Arena usada por TFLite Micro: %u bytes\n",
                unsigned(it.arena_used_bytes()));
}
