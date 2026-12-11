// PID discreto en forma posicional, el mismo que control/pid.py:
//   P = kp·(r − y)
//   I = I + ki·dt·e                         (si no satura hacia fuera)
//   D = a·D − kd·(1 − a)·(y − y_previa)/dt, a = tf/(tf + dt)
//   u = sat(P + I + D)
// La derivada se toma de la medida, no del error: un salto de la
// referencia no da un pico de tensión. tf filtra el ruido del encoder.
#pragma once
#include <math.h>

struct Pid {
  float kp = 0, ki = 0, kd = 0;   // ganancias en forma paralela
  float dt = 1e-3f;               // periodo de muestreo, s
  float uMin = -1, uMax = 1;      // límites de la salida
  float tf = 0;                   // filtro de la derivada, s
  bool antiWindup = true;         // integración condicional
  float integral = 0, derivada = 0, yPrevia = NAN;

  void reiniciar() { integral = 0; derivada = 0; yPrevia = NAN; }

  float actualizar(float r, float y) {
    const float e = r - y;
    const float p = kp * e;
    if (!isnan(yPrevia) && kd != 0) {
      const float a = tf / (tf + dt);
      derivada = a * derivada - kd * (1 - a) * (y - yPrevia) / dt;
    }
    yPrevia = y;
    const float iNueva = integral + ki * dt * e;
    const float u = p + iNueva + derivada;
    const bool fuera = (u > uMax && e > 0) || (u < uMin && e < 0);
    if (!antiWindup || !fuera) integral = iNueva;
    return fminf(fmaxf(u, uMin), uMax);
  }
};
