// 14b: generador de tonos hacia un amplificador MAX98357 (I2S
// Philips, 16 bits, estéreo, 44,1 kHz). La fase se lleva en un
// acumulador de 32 bits: cada muestra suma f·2^32/FS y los 8 bits
// altos eligen la entrada de una tabla de seno de 256 valores.
// Por el monitor serie: un número cambia la frecuencia (Hz) y
// «+» o «-» suben o bajan el volumen 6 dB.
#include <Arduino.h>
#include <ESP_I2S.h>
#include "pines_i2s.h"

constexpr uint32_t FS = 44100;     // muestras por segundo
constexpr size_t TRAMAS = 256;     // tramas estéreo por escritura

I2SClass i2s;
int16_t tabla[256];
int16_t bloque[2 * TRAMAS];        // izquierda, derecha, izquierda...
uint32_t fase = 0, incremento = 0;
int atenuacion = 2;                // volumen = 2^-atenuacion

void fijarFrecuencia(float f) {
  incremento = (uint32_t)(f * 4294967296.0 / FS);
  Serial.printf("Tono %.1f Hz, volumen -%d dB\n", f, 6 * atenuacion);
}

void setup() {
  Serial.begin(115200);
  delay(500);
  for (int k = 0; k < 256; k++)
    tabla[k] = (int16_t)(32767 * sinf(2.0f * (float)M_PI * k / 256));
  i2s.setPins(PIN_BCLK, PIN_WS, PIN_DOUT);
  if (!i2s.begin(I2S_MODE_STD, FS, I2S_DATA_BIT_WIDTH_16BIT,
                 I2S_SLOT_MODE_STEREO)) {
    Serial.println("No arranca el I2S");
    while (true) delay(1000);
  }
  fijarFrecuencia(440.0f);
}

void loop() {
  if (Serial.available()) {
    String orden = Serial.readStringUntil('\n');
    orden.trim();
    if (orden == "+" && atenuacion > 0) atenuacion--;
    else if (orden == "-" && atenuacion < 12) atenuacion++;
    float f = orden.toFloat();
    if (f > 0 && f < FS / 2) fijarFrecuencia(f);
    else fijarFrecuencia(incremento * (float)FS / 4294967296.0f);
  }
  for (size_t k = 0; k < TRAMAS; k++) {
    int16_t v = tabla[fase >> 24] >> atenuacion;
    bloque[2 * k] = v;      // canal izquierdo
    bloque[2 * k + 1] = v;  // canal derecho
    fase += incremento;     // se desborda solo: la fase es circular
  }
  // write() espera a que haya sitio en los búferes de DMA: el ritmo
  // lo marca el reloj del I2S, no este bucle
  i2s.write((uint8_t*)bloque, sizeof(bloque));
}
