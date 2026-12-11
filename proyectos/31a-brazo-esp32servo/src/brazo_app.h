// Órdenes por serie y trayectorias del brazo, comunes a 31a y 31b.
// Protocolo (el de repo/python/robot/mando_brazo.py):
//   p X Y Z T   punta a (X, Y, Z) mm en línea recta en T ms
//   j A B C T   articulaciones a A, B, C grados en T ms
//   ?           estado
// Respuestas: «ok A B C», «fin X Y Z», «error …», «estado …».
// Cada 20 ms (el periodo del servo) se calcula el punto de la
// trayectoria y se llama a escribir() con los tres anchos de pulso.
#pragma once
#include <Arduino.h>
#include "brazo.h"

namespace app {

using Escribir = void (*)(const float us[3]);

brazo::Geometria geo;
brazo::Servo servos[3] = {
    {500, 2400, 1.5707963f, 1},  // base: q1 = 0 → servo a 90°
    {500, 2400, 0.0f, 1},        // hombro: q2 = 0 → servo a 0°
    {500, 2400, 2.6179939f, 1},  // codo: q3 = −150° → servo a 0°
};
float q[3] = {0, 1.5707963f, -1.5707963f};  // postura actual
float qIni[3], qFin[3], pIni[3], pFin[3];
bool cartesiano = false, moviendo = false;
uint32_t t0 = 0, duracion = 1;
Escribir escribir = nullptr;

void aplicar() {
  float us[3];
  for (int i = 0; i < 3; i++) us[i] = servos[i].pulso(q[i]);
  escribir(us);
}

void empezar(bool cart, const float destino[3], uint32_t ms) {
  float qDest[3];
  if (cart) {  // comprueba el final (y el camino se irá comprobando)
    const auto r = brazo::inversa(geo, destino, qDest);
    if (r != brazo::Resultado::Ok) {
      Serial.println(r == brazo::Resultado::FueraDeAlcance
                         ? "error inalcanzable" : "error limites");
      return;
    }
    brazo::directa(geo, q, pIni);
    memcpy(pFin, destino, sizeof(pFin));
  } else {
    memcpy(qDest, destino, sizeof(qDest));
    for (int i = 0; i < 3; i++) {
      if (qDest[i] < geo.qMin[i] || qDest[i] > geo.qMax[i]) {
        Serial.println("error limites");
        return;
      }
    }
  }
  memcpy(qIni, q, sizeof(qIni));
  memcpy(qFin, qDest, sizeof(qFin));
  cartesiano = cart;
  duracion = ms > 0 ? ms : 1;
  t0 = millis();
  moviendo = true;
  Serial.printf("ok %.1f %.1f %.1f\n", degrees(qDest[0]),
                degrees(qDest[1]), degrees(qDest[2]));
}

// Llamar cada 20 ms: avanza la trayectoria y mueve los servos
void paso() {
  if (!moviendo) return;
  const float s = brazo::quintica(float(millis() - t0) / duracion);
  if (cartesiano) {  // punta en línea recta: inversa en cada punto
    float p[3], qn[3];
    for (int i = 0; i < 3; i++)
      p[i] = pIni[i] + s * (pFin[i] - pIni[i]);
    if (brazo::inversa(geo, p, qn) == brazo::Resultado::Ok)
      memcpy(q, qn, sizeof(q));
  } else {          // cada articulación con su quíntica
    for (int i = 0; i < 3; i++)
      q[i] = qIni[i] + s * (qFin[i] - qIni[i]);
  }
  aplicar();
  if (s >= 1.0f) {
    moviendo = false;
    float p[3];
    brazo::directa(geo, q, p);
    Serial.printf("fin %.1f %.1f %.1f\n", p[0] * 1e3f, p[1] * 1e3f,
                  p[2] * 1e3f);
  }
}

void orden(String l) {
  l.trim();
  float n[4] = {0, 0, 0, 0};
  int k = 0, i = l.indexOf(' ');
  while (i > 0 && k < 4) {
    const int j = l.indexOf(' ', i + 1);
    n[k++] = l.substring(i + 1, j < 0 ? l.length() : j).toFloat();
    i = j;
  }
  if (l.startsWith("p") && k == 4) {
    const float p[3] = {n[0] / 1e3f, n[1] / 1e3f, n[2] / 1e3f};
    empezar(true, p, uint32_t(n[3]));
  } else if (l.startsWith("j") && k == 4) {
    const float d[3] = {radians(n[0]), radians(n[1]), radians(n[2])};
    empezar(false, d, uint32_t(n[3]));
  } else if (l.startsWith("?")) {
    float p[3];
    brazo::directa(geo, q, p);
    Serial.printf("estado %.1f %.1f %.1f %.1f %.1f %.1f\n", p[0] * 1e3f,
                  p[1] * 1e3f, p[2] * 1e3f, degrees(q[0]),
                  degrees(q[1]), degrees(q[2]));
  } else if (l.length()) {
    Serial.println("error orden");
  }
}

}  // namespace app
