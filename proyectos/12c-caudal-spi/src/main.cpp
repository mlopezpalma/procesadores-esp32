// Capítulo 12 — Caudal SPI medido con esp_timer.
// Con un puente entre MOSI y MISO, envía 4096 B a varias
// frecuencias de tres maneras y comprueba que vuelven intactos.
#include <Arduino.h>
#include <SPI.h>
#include <esp_timer.h>
#include "pines_spi.h"

constexpr size_t BLOQUE = 4096;            // bytes por medida
const uint32_t FRECUENCIAS[] = {1000000, 10000000, 20000000,
                                40000000, 80000000};
uint8_t salida[BLOQUE], entrada[BLOQUE];

// Microsegundos que tarda una manera de enviar el bloque
int64_t medir(int manera, uint32_t hz) {
  memset(entrada, 0, BLOQUE);
  SPI.beginTransaction(SPISettings(hz, MSBFIRST, SPI_MODE0));
  digitalWrite(PIN_CS, LOW);
  const int64_t t0 = esp_timer_get_time();
  if (manera == 0) {                       // un byte por llamada
    for (size_t i = 0; i < BLOQUE; i++) {
      entrada[i] = SPI.transfer(salida[i]);
    }
  } else if (manera == 1) {                // trozos de 64 B
    for (size_t i = 0; i < BLOQUE; i += 64) {
      SPI.transferBytes(salida + i, entrada + i, 64);
    }
  } else {                                 // todo de una vez
    SPI.transferBytes(salida, entrada, BLOQUE);
  }
  const int64_t t1 = esp_timer_get_time();
  digitalWrite(PIN_CS, HIGH);
  SPI.endTransaction();
  return t1 - t0;
}

size_t contarErrores() {
  size_t n = 0;
  for (size_t i = 0; i < BLOQUE; i++) n += entrada[i] != salida[i];
  return n;
}

void setup() {
  Serial.begin(115200);
  delay(1500);
  for (size_t i = 0; i < BLOQUE; i++) salida[i] = i * 37 + 11;
  pinMode(PIN_CS, OUTPUT);
  digitalWrite(PIN_CS, HIGH);
  SPI.begin(PIN_SCK, PIN_MISO, PIN_MOSI, PIN_CS);
}

void loop() {
  const char *nombre[3] = {"transfer()", "64 B", "4096 B"};
  Serial.println("  MHz  manera        us     MB/s  errores");
  for (uint32_t hz : FRECUENCIAS) {
    for (int manera = 0; manera < 3; manera++) {
      const int64_t us = medir(manera, hz);
      const float mbs = (float)BLOQUE / us;   // B/us = MB/s
      Serial.printf("%5lu  %-10s %7lld %8.2f %8u\n",
                    (unsigned long)(hz / 1000000), nombre[manera],
                    (long long)us, mbs, (unsigned)contarErrores());
    }
  }
  Serial.println();
  delay(5000);
}
