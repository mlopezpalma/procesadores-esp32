// Capítulo de voz, proyecto 70a — Reducción de ruido en tiempo real.
// El INMP441 entra a 16 kHz; cada bloque de 256 muestras (16 ms) pasa
// por dsp::ReductorRuido y sale por el MAX98357. Por el monitor serie:
//   0 sin procesar   p puerta espectral   s sustracción   w Wiener
// Cada segundo escribe el modo, el tiempo de cálculo por bloque
// (esp_timer) frente a los 16 ms que hay, y el nivel del ruido.
#include <Arduino.h>
#include "dsp_libro.h"
#include "esp_timer.h"
#include "pines.h"

constexpr uint32_t FS = 16000;
constexpr int H = dsp::ReductorRuido::H;  // 256 muestras = 16 ms
constexpr float GANANCIA = 8.0f;          // +18 dB: voz a buen nivel

audio::Cadena cadena;
dsp::ReductorRuido reductor;              // 13 kB: global, no en pila
float x[H], y[H];
bool activo = true;
int64_t microsTotal = 0;
int bloques = 0;

void atenderTeclado() {
  if (!Serial.available()) return;
  const char c = Serial.read();
  const char* nombres[] = {"puerta", "sustracción", "Wiener"};
  if (c == '0') activo = false;
  if (c == 'p' || c == 's' || c == 'w') {
    activo = true;
    reductor.modo = c == 'p' ? 0 : (c == 's' ? 1 : 2);
    reductor.inicia();                    // vuelve a medir el ruido
  }
  Serial.printf("Modo: %s\n",
                activo ? nombres[reductor.modo] : "directo");
}

void setup() {
  Serial.begin(115200);
  reductor.inicia();
  if (!cadena.inicia(PINES, FS, 4, H)) Serial.println("Sin I2S");
  Serial.println("70a: 0 directo | p puerta | s sustracción | "
                 "w Wiener");
  Serial.println("Calla 0,2 s al empezar: mide el ruido");
}

void loop() {                             // el ritmo lo marca el I2S
  cadena.lee(x, H);
  for (int i = 0; i < H; i++) x[i] *= GANANCIA;
  const int64_t t0 = esp_timer_get_time();
  if (activo) {
    reductor.bloque(x, y);
  } else {
    memcpy(y, x, sizeof y);
  }
  microsTotal += esp_timer_get_time() - t0;
  cadena.escribe(y, H);
  if (++bloques == (int)(FS / H)) {       // ≈ 1 s
    const float us = (float)microsTotal / bloques;
    double r = 0;                         // ruido medio por cajón
    for (int k = 0; k < dsp::ReductorRuido::K; k++)
      r += reductor.ruido()[k];
    r /= dsp::ReductorRuido::K;
    Serial.printf("%.0f µs por bloque (%.1f %% de 16 ms) | ruido "
                  "%.1f dB | última trama: %s\n",
                  us, us / 160.0f, 10 * log10(r + 1e-20),
                  reductor.ultima_ruido ? "ruido" : "voz");
    microsTotal = 0;
    bloques = 0;
  }
  atenderTeclado();
}
