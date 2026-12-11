// Capítulo de voz, proyecto 70b — Dos micrófonos separados 4 cm.
//   h  retardo y suma apuntando a ANGULO (+ y − lo giran 15°)
//   n  cancelación de ruido NLMS: el micrófono 2 (lejos de la boca,
//      junto a la fuente de ruido) es la referencia
//   d  solo el micrófono 1
// Cada segundo escribe de dónde llega más energía: 13 haces de −90°
// a +90°, uno cada 15°, sobre el mismo bloque (respuesta dirigida).
#include <Arduino.h>
#include "dsp_libro.h"
#include "esp_timer.h"
#include "estereo.h"

#if CONFIG_IDF_TARGET_ESP32
constexpr int PIN_BCLK = 26, PIN_WS = 25, PIN_SD = 33;    // micros
constexpr int PIN_ABCLK = 27, PIN_AWS = 13, PIN_ADIN = 22;  // MAX98357
#elif CONFIG_IDF_TARGET_ESP32S3
constexpr int PIN_BCLK = 5, PIN_WS = 6, PIN_SD = 15;
constexpr int PIN_ABCLK = 16, PIN_AWS = 17, PIN_ADIN = 7;
#endif
constexpr uint32_t FS = 16000;
constexpr float SEPARACION = 0.04f;   // m entre micrófonos
constexpr int N = Estereo::N, L = 64, HACES = 13;
constexpr float GANANCIA = 8.0f;

Estereo mics;
dsp::RetardoSuma haz, barrido[HACES];
dsp::FiltroNLMS nlms;
float w[L], memoria[2 * L];
float x1[N], x2[N], y[N];
float energia[HACES];
int angulo = 0, bloques = 0;
char modo = 'h';
int64_t tiempoUs = 0;

void apunta(int grados) {
  angulo = constrain(grados, -90, 90);
  haz.inicia(SEPARACION, angulo, FS);
  Serial.printf("Haz a %d° (retardo %.2f muestras)\n", angulo,
                haz.retardo_muestras());
}

void setup() {
  Serial.begin(115200);
  if (!mics.inicia(PIN_BCLK, PIN_WS, PIN_SD, PIN_ABCLK, PIN_AWS,
                   PIN_ADIN, FS))
    Serial.println("Sin I2S");
  apunta(0);
  for (int k = 0; k < HACES; k++)
    barrido[k].inicia(SEPARACION, -90 + 15 * k, FS);
  nlms.inicia(w, memoria, L);
  nlms.mu = 0.1f;
  Serial.println("70b: h haz | + − giran | n NLMS | d directo");
}

void loop() {
  mics.lee(x1, x2, N);
  const int64_t t0 = esp_timer_get_time();
  for (int i = 0; i < N; i++) {
    const float a = x1[i] * GANANCIA, b = x2[i] * GANANCIA;
    if (modo == 'h') y[i] = haz.paso(a, b);
    else if (modo == 'n') y[i] = nlms.paso(b, a);  // ref, deseada
    else y[i] = a;
    for (int k = 0; k < HACES; k++) {      // ¿de dónde viene?
      const float v = barrido[k].paso(a, b);
      energia[k] += v * v;
    }
  }
  tiempoUs += esp_timer_get_time() - t0;
  mics.escribe(y, N);
  if (++bloques == (int)(FS / N)) {
    int mejor = 0;
    for (int k = 1; k < HACES; k++)
      if (energia[k] > energia[mejor]) mejor = k;
    const float contraste =
        10 * log10f(energia[mejor] / (energia[0] + energia[12] + 1e-12f)
                    * 2);
    Serial.printf("Modo %c | voz desde %+d° (%.1f dB sobre los "
                  "extremos) | %lld µs/bloque\n",
                  modo, -90 + 15 * mejor, contraste,
                  tiempoUs / bloques);
    for (int k = 0; k < HACES; k++) energia[k] = 0;
    bloques = 0;
    tiempoUs = 0;
  }
  if (Serial.available()) {
    const char c = Serial.read();
    if (c == '+') apunta(angulo + 15);
    if (c == '-') apunta(angulo - 15);
    if (c == 'h' || c == 'n' || c == 'd') modo = c;
  }
}
