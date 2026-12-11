// Capítulo 64, proyecto 64a — Banco de filtros FIR e IIR en la placa.
// Los coeficientes vienen de coef_filtros.h (generado en Python con
// SciPy) y los filtros de la cabecera común dsp_libro.h. Órdenes por
// el monitor serie:
//   i  respuesta al impulso      e  respuesta al escalón
//   b  barrido senoidal digital: ganancia en dB a cada frecuencia
//   s  enviar muestras: «s» y luego números (uno por línea) hasta «.»;
//      la placa devuelve, por cada uno, las salidas de los 4 filtros
#include <Arduino.h>
#include "coef_filtros.h"
#include "dsp_libro.h"

constexpr float FS = 16000.0f;             // Hz, la del diseño
dsp::FirF32 firF;                          // remez, float
dsp::FirQ15 firQ;                          // remez, Q15
dsp::SosF32<4> butterF;                    // Butterworth, float
dsp::SosQ14<4> butterQ;                    // Butterworth, Q15/Q14
float memF[2 * FIR_REMEZ_N];               // líneas de retardo dobles
int16_t memQ[2 * FIR_REMEZ_N];

void reinicia() {
  firF.inicia(FIR_REMEZ_F32, FIR_REMEZ_N, memF);
  firQ.inicia(FIR_REMEZ_Q15, FIR_REMEZ_N, memQ);
  butterF.inicia(SOS_BUTTER_F32, SOS_BUTTER_SECCIONES);
  butterQ.inicia(SOS_BUTTER_Q14, SOS_BUTTER_SECCIONES);
}

// Una muestra x (fondo de escala ±1) por los cuatro filtros
void cuatro(float x, float y[4]) {
  const int16_t xq = dsp::satura16(lroundf(x * 32768.0f));
  y[0] = firF.paso(x);
  y[1] = firQ.paso(xq) / 32768.0f;
  y[2] = butterF.paso(x);
  y[3] = butterQ.paso(xq) / 32768.0f;
}

// Impulso (escalon = false) o escalón de amplitud 0,5: 64 muestras
void respuesta(bool escalon) {
  reinicia();
  Serial.println("n,fir_f32,fir_q15,butter_f32,butter_q15");
  for (int n = 0; n < 64; n++) {
    const float x = (escalon || n == 0) ? 0.5f : 0.0f;
    float y[4];
    cuatro(x, y);
    Serial.printf("%d,%.6f,%.6f,%.6f,%.6f\n", n, y[0], y[1], y[2],
                  y[3]);
  }
}

// Barrido: seno de amplitud 0,5; se descarta el transitorio y se mide
// la amplitud de salida por su valor eficaz en 1600 muestras (0,1 s)
void barrido() {
  Serial.println("f_hz,fir_f32_db,fir_q15_db,butter_f32_db,"
                 "butter_q15_db");
  for (float f = 250; f < FS / 2; f += 250) {
    reinicia();
    double e[4] = {0, 0, 0, 0};
    const float w = 2.0f * (float)M_PI * f / FS;
    for (int n = 0; n < 2400; n++) {
      float y[4];
      cuatro(0.5f * sinf(w * n), y);
      if (n >= 800)
        for (int k = 0; k < 4; k++) e[k] += (double)y[k] * y[k];
    }
    Serial.printf("%.0f", f);
    for (int k = 0; k < 4; k++) {   // 0,5/√2 de valor eficaz = 0 dB
      const double rms = sqrt(e[k] / 1600);
      Serial.printf(",%.2f", 20 * log10(rms / 0.35355339 + 1e-9));
    }
    Serial.println();
  }
}

// Filtra lo que llega por el puerto serie (para comparar en el PC)
void muestras() {
  reinicia();
  String linea;
  while (true) {
    linea = Serial.readStringUntil('\n');
    linea.trim();
    if (linea == ".") break;
    if (linea.length() == 0) continue;
    float y[4];
    cuatro(linea.toFloat(), y);
    Serial.printf("%.7f,%.7f,%.7f,%.7f\n", y[0], y[1], y[2], y[3]);
  }
}

void setup() {
  Serial.begin(115200);
  Serial.setTimeout(5000);
  delay(1000);
  Serial.printf("64a: FIR de %d coef. y Butterworth de %d secciones, "
                "fs = %.0f Hz. Ordenes: i e b s\n", FIR_REMEZ_N,
                SOS_BUTTER_SECCIONES, FS);
  reinicia();
}

void loop() {
  if (!Serial.available()) return;
  switch (Serial.read()) {
    case 'i': respuesta(false); break;
    case 'e': respuesta(true); break;
    case 'b': barrido(); break;
    case 's': muestras(); break;
  }
}
