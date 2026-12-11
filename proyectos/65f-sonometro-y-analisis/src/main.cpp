// Capítulo 65, proyecto 65f — Análisis del sonido con el INMP441 a
// 48 kHz. Elige el modo con una letra en el monitor serie:
//   s  sonómetro: dB(A) con el filtro de ponderación A (IEC 61672-1),
//      nivel equivalente en 125 ms y en 1 s (media lineal)
//   d  DTMF por Goertzel, a 8 kHz (diezmado por 6), bloques de 205
//   a  afinador por autocorrelación, a 12 kHz (diezmado por 4)
//   v  detector de voz por energía y cruces por cero, a 16 kHz
// Sin calibrar: el nivel usa la sensibilidad típica de la hoja de
// datos del INMP441 (−26 dBFS con 94 dB SPL), ±3 dB entre unidades.
#include <Arduino.h>
#include "coef_audio.h"
#include "dsp_libro.h"
#include "pines.h"

constexpr uint32_t FS = 48000;
constexpr int BLOQUE = 480;             // 10 ms
constexpr float SPL_DESDE_DBFS = 94.0f + 26.0f;
audio::Cadena cadena;
dsp::SosF32<3> ponderacionA;
dsp::DetectorVoz voz;
float x[BLOQUE];
char modo = 's';

// Diezmado sencillo: media de m muestras (un FIR de m coeficientes
// iguales, con ceros en fs/m, 2fs/m...) y una de cada m
int diezma(const float* x, int n, int m, float* y) {
  for (int i = 0; i < n / m; i++) {
    float s = 0;
    for (int k = 0; k < m; k++) s += x[i * m + k];
    y[i] = s / m;
  }
  return n / m;
}

void sonometro() {
  static double e125 = 0, e1s = 0;
  static int n125 = 0, n1s = 0;
  for (int i = 0; i < BLOQUE; i++) {
    const double v = ponderacionA.paso(x[i]);
    e125 += v * v;
    e1s += v * v;
  }
  n125 += BLOQUE;
  n1s += BLOQUE;
  if (n125 >= FS / 8) {                 // 125 ms
    const float dbfs = 10 * log10(2 * e125 / n125 + 1e-20);
    Serial.printf("LAeq,125ms %.1f dB(A)", dbfs + SPL_DESDE_DBFS);
    e125 = 0; n125 = 0;
    if (n1s >= (int)FS) {
      Serial.printf("  LAeq,1s %.1f dB(A)",
                    10 * log10(2 * e1s / n1s + 1e-20) + SPL_DESDE_DBFS);
      e1s = 0; n1s = 0;
    }
    Serial.println();
  }
}

void tonos() {                          // 205 muestras a 8 kHz
  static float y[205];
  static int lleno = 0;
  static char ultima = 0;
  float d[BLOQUE / 6];
  const int n = diezma(x, BLOQUE, 6, d);
  for (int i = 0; i < n; i++) {
    y[lleno++] = d[i];
    if (lleno < 205) continue;
    lleno = 0;
    const char t = dsp::dtmf(y, 205, FS / 6.0f);
    if (t && t != ultima) Serial.printf("tecla %c\n", t);
    ultima = t;
  }
}

void afinador() {                       // 1024 muestras a 12 kHz
  static float y[1024];
  static int lleno = 0;
  float d[BLOQUE / 4];
  const int n = diezma(x, BLOQUE, 4, d);
  for (int i = 0; i < n && lleno < 1024; i++) y[lleno++] = d[i];
  if (lleno < 1024) return;
  lleno = 0;
  const float f = dsp::tono_autocorrelacion(y, 1024, FS / 4.0f, 70,
                                            1000);
  if (f <= 0) return;
  const float semitonos = 12 * log2f(f / 440.0f);   // La4 = 440 Hz
  const int nota = (int)lroundf(semitonos);
  static const char* NOMBRES[12] = {"La", "La#", "Si", "Do", "Do#",
      "Re", "Re#", "Mi", "Fa", "Fa#", "Sol", "Sol#"};
  Serial.printf("%.2f Hz  %s  %+.0f cents\n", f,
                NOMBRES[((nota % 12) + 12) % 12],
                100 * (semitonos - nota));
}

void detectorVoz() {                    // tramas de 160 a 16 kHz
  float d[BLOQUE / 3];
  const int n = diezma(x, BLOQUE, 3, d);
  static bool antes = false;
  const bool ahora = voz.bloque(d, n);
  if (ahora != antes)
    Serial.printf("%s (%.1f dBFS, zcr %.2f)\n", ahora ? "VOZ" : "---",
                  voz.ultima_energia, voz.ultima_zcr);
  antes = ahora;
}

void setup() {
  Serial.begin(115200);
  ponderacionA.inicia(SOS_PONDERACION_A_F32,
                      SOS_PONDERACION_A_SECCIONES);
  if (!cadena.inicia(PINES, FS, 4, BLOQUE)) Serial.println("Sin I2S");
  Serial.println("65f: s sonometro | d DTMF | a afinador | v voz");
}

void loop() {
  if (Serial.available()) {
    const char c = Serial.read();
    if (strchr("sdav", c)) modo = c;
  }
  cadena.lee(x, BLOQUE);
  switch (modo) {
    case 's': sonometro(); break;
    case 'd': tonos(); break;
    case 'a': afinador(); break;
    default: detectorVoz(); break;
  }
}
