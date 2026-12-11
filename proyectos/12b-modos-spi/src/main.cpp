// Capítulo 12 — Los cuatro modos SPI contra una flash W25Q.
// La memoria solo admite los modos 0 y 3: en los modos 1 y 2 el
// maestro lee en el flanco equivocado y el JEDEC sale desplazado.
#include <Arduino.h>
#include <SPI.h>
#include "pines_spi.h"

constexpr uint32_t RELOJ_HZ = 1000000;    // 1 MHz: fácil de capturar
constexpr uint8_t ORDEN_JEDEC = 0x9F;
const uint8_t MODOS[4] = {SPI_MODE0, SPI_MODE1, SPI_MODE2, SPI_MODE3};

// Lee los tres bytes del JEDEC en el modo pedido
uint32_t leerJedec(int modo) {
  SPI.beginTransaction(SPISettings(RELOJ_HZ, MSBFIRST, MODOS[modo]));
  digitalWrite(PIN_CS, LOW);
  SPI.transfer(ORDEN_JEDEC);
  uint32_t id = 0;
  for (int i = 0; i < 3; i++) {
    id = (id << 8) | SPI.transfer(0x00);
  }
  digitalWrite(PIN_CS, HIGH);
  SPI.endTransaction();
  return id;
}

void setup() {
  Serial.begin(115200);
  delay(1500);
  pinMode(PIN_CS, OUTPUT);
  digitalWrite(PIN_CS, HIGH);
  SPI.begin(PIN_SCK, PIN_MISO, PIN_MOSI, PIN_CS);
}

void loop() {
  const uint32_t referencia = leerJedec(0);   // modo 0: correcto
  Serial.printf("Referencia (modo 0): %06lX\n",
                (unsigned long)referencia);
  for (int modo = 0; modo < 4; modo++) {
    const uint32_t id = leerJedec(modo);
    const int cpol = modo >> 1, cpha = modo & 1;
    Serial.printf("modo %d (CPOL=%d CPHA=%d): %06lX  %s\n", modo,
                  cpol, cpha, (unsigned long)id,
                  id == referencia ? "bien" : "MAL");
  }
  Serial.println();
  delay(3000);
}
