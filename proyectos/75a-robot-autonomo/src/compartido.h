// Lo que se cruzan las tareas de los dos núcleos. Cada campo tiene un
// solo escritor (el comentario dice cuál); todos se leen y se escriben
// dentro de una sección crítica con spinlock, que vale entre núcleos.
#pragma once
#include <Arduino.h>
#include "cinematica.h"
#include "comportamiento.h"

struct Compartido {
  // control (núcleo 1)
  Pose pose;
  float v = 0, w = 0;            // medidas por los encoders
  float wGiro = 0;               // giro medido por la IMU, rad/s
  float inclinacion = 0;         // grados respecto a la vertical
  // visión (núcleo 1)
  bool lineaVista = false;
  float eLinea = 0;
  int32_t tLinea = 0;            // ms de la captura
  // sensores (núcleo 0)
  float dObst = INFINITY;        // m
  int32_t tObst = 0;
  float dPersona = INFINITY;     // m
  int32_t tPersona = 0;          // ms de la última trama del radar
  float vBateria = 12, iBateria = 0;  // V, A
  // mando BLE y MQTT (núcleo 0)
  robot::Orden orden = robot::NINGUNA;  // se consume al leerla
  float vMando = 0, wMando = 0;
  int32_t tMando = 0;
  // comportamiento (núcleo 0)
  float vRef = 0, wRef = 0;
  robot::Estado estado = robot::ESPERA;
  robot::Motivo motivo = robot::SIN_FALLO;
  uint32_t latido = 0;           // sube en cada paso del comportamiento
  // tiempos de cálculo, µs (cada tarea el suyo)
  uint32_t usControl = 0, usVision = 0, usComp = 0, usSensores = 0;
};

extern Compartido comp;
extern portMUX_TYPE cerrojo;
extern SemaphoreHandle_t busI2C;   // el I2C lo usan los dos núcleos

// Ejecuta f() con el spinlock tomado: f debe ser cortísima.
template <typename F>
inline void conCerrojo(F f) {
  portENTER_CRITICAL(&cerrojo);
  f();
  portEXIT_CRITICAL(&cerrojo);
}

inline void maximo(uint32_t& m, uint32_t valor) {
  if (valor > m) m = valor;
}

// Tareas (cada una en su archivo)
void tareaControl(void*);
void tareaVision(void*);
void tareaSensores(void*);
void tareaComportamiento(void*);
void tareaTelemetria(void*);
void iniciarMando();          // NimBLE: servicio del mando
void notificarMando(const Compartido& c);
extern TaskHandle_t manejadorControl;
