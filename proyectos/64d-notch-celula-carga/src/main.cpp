// Capítulo 64, proyecto 64d — Célula de carga con HX711 a 80 Hz:
// un notch quita la interferencia de la red, que al muestrear a 80 Hz
// aparece plegada en |50 − 80| = 30 Hz (o en 20 Hz con red de 60 Hz);
// un Butterworth de 3 Hz evita el aliasing y se diezma por 8 a 10 Hz.
// Imprime CSV para el trazador serie: bruto, con notch y diezmado.
#include <Arduino.h>
#include "coef_filtros.h"
#include "dsp_libro.h"
#include "hx711.h"

#if CONFIG_IDF_TARGET_ESP32
constexpr int PIN_DOUT = 32, PIN_SCK = 33;
#else   // S2, S3, C3, C6 y H2: ni de arranque ni de USB
constexpr int PIN_DOUT = 4, PIN_SCK = 5;
#endif
constexpr bool RED_60HZ = false;   // true en América
constexpr int DIEZMO = 8;          // 80 Hz -> 10 Hz
constexpr float CUENTAS_POR_GRAMO = 420.0f;  // calibra con un peso

HX711 celula;
dsp::SosF32<1> notch;
dsp::SosF32<2> antialias;
int32_t cero = 0;
int n = 0;

void setup() {
  Serial.begin(115200);
  delay(1000);
  celula.inicia(PIN_DOUT, PIN_SCK);
  notch.inicia(RED_60HZ ? SOS_NOTCH_RED60_F32 : SOS_NOTCH_RED50_F32, 1);
  antialias.inicia(SOS_DIEZMA_F32, SOS_DIEZMA_SECCIONES);
  int64_t s = 0;                   // tara: media de 80 lecturas (1 s)
  for (int i = 0; i < 80;) {
    if (celula.listo()) { s += celula.lee(); i++; }
  }
  cero = s / 80;
  Serial.println("bruto_g,notch_g,diezmado_g");
}

void loop() {
  if (!celula.listo()) return;     // nuevo dato cada 12,5 ms
  const float g = (celula.lee() - cero) / CUENTAS_POR_GRAMO;
  const float yn = notch.paso(g);
  const float yd = antialias.paso(yn);
  if (++n % DIEZMO == 0)           // 1 de cada 8, ya sin alias
    Serial.printf("%.2f,%.2f,%.2f\n", g, yn, yd);
}
