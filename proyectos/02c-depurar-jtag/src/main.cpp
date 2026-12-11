// Capítulo 2 — Un error para cazarlo con el depurador.
// Calcula la media de diez lecturas simuladas. Tiene un fallo a
// propósito: el bucle da una vuelta de más. Pon un punto de ruptura
// en la línea del bucle y mira cómo cambian i y suma.
#include <Arduino.h>

constexpr int N_LECTURAS = 10;

// En un struct, centinela va justo detrás del vector: el fallo la lee
struct Datos {
  int lecturas[N_LECTURAS];  // valores simulados de un sensor
  int centinela;             // variable vecina que el fallo lee
} datos = {{0}, 1000};

// Rellena las lecturas con 10, 20, …, 100
void rellenar() {
  for (int i = 0; i < N_LECTURAS; i++) {
    datos.lecturas[i] = 10 * (i + 1);
  }
}

// Media de las lecturas. FALLO: <= en lugar de <
float media() {
  int suma = 0;
  for (int i = 0; i <= N_LECTURAS; i++) {
    suma += datos.lecturas[i];
  }
  return float(suma) / N_LECTURAS;
}

void setup() {
  Serial.begin(115200);
  delay(1500);
  rellenar();
  Serial.printf("Centinela en %p, lecturas en %p\n",
                (void *)&datos.centinela, (void *)datos.lecturas);
}

void loop() {
  const float m = media();
  Serial.printf("Media = %.1f (debería ser 55.0)\n", m);
  delay(2000);
}
