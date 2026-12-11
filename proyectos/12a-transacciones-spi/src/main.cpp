// Capítulo 12 — Transacciones SPI con SPIClass.
// Lee el identificador JEDEC (orden 0x9F), el registro de estado
// (0x05) y los 16 primeros bytes (0x03) de una flash W25Q externa.
#include <Arduino.h>
#include <SPI.h>
#include "pines_spi.h"

constexpr uint32_t RELOJ_HZ = 10000000;   // 10 MHz, modo 0
constexpr uint8_t ORDEN_JEDEC = 0x9F;     // fabricante, tipo, tamaño
constexpr uint8_t ORDEN_ESTADO = 0x05;    // registro de estado 1
constexpr uint8_t ORDEN_LEER = 0x03;      // lectura normal

// Velocidad, orden de bits y modo viajan juntos en cada transacción
const SPISettings ajustes(RELOJ_HZ, MSBFIRST, SPI_MODE0);

// Una transacción: toma el bus, baja CS, intercambia y lo suelta
void transaccion(const uint8_t *orden, size_t n_orden,
                 uint8_t *respuesta, size_t n_resp) {
  SPI.beginTransaction(ajustes);
  digitalWrite(PIN_CS, LOW);
  for (size_t i = 0; i < n_orden; i++) {
    SPI.transfer(orden[i]);              // lo recibido se descarta
  }
  for (size_t i = 0; i < n_resp; i++) {
    respuesta[i] = SPI.transfer(0x00);   // relleno para dar reloj
  }
  digitalWrite(PIN_CS, HIGH);
  SPI.endTransaction();
}

void setup() {
  Serial.begin(115200);
  delay(1500);
  pinMode(PIN_CS, OUTPUT);
  digitalWrite(PIN_CS, HIGH);            // CS inactivo desde el inicio
  SPI.begin(PIN_SCK, PIN_MISO, PIN_MOSI, PIN_CS);
  Serial.printf("SPI: SCK=%d MISO=%d MOSI=%d CS=%d a %lu Hz\n",
                PIN_SCK, PIN_MISO, PIN_MOSI, PIN_CS,
                (unsigned long)RELOJ_HZ);
}

void loop() {
  uint8_t id[3];
  transaccion(&ORDEN_JEDEC, 1, id, 3);
  Serial.printf("JEDEC: %02X %02X %02X", id[0], id[1], id[2]);
  if (id[0] == 0xFF && id[1] == 0xFF) {
    Serial.println("  -> MISO al aire o memoria sin alimentar");
  } else if (id[0] == 0x00 && id[1] == 0x00) {
    Serial.println("  -> MISO a masa o CS no llega a la memoria");
  } else {
    Serial.printf("  -> fabricante 0x%02X, %lu KB\n", id[0],
                  (unsigned long)((1UL << id[2]) / 1024));
  }

  uint8_t estado;
  transaccion(&ORDEN_ESTADO, 1, &estado, 1);
  Serial.printf("Estado: 0x%02X (ocupada=%d)\n", estado, estado & 1);

  const uint8_t leer[4] = {ORDEN_LEER, 0x00, 0x00, 0x00};
  uint8_t datos[16];
  transaccion(leer, 4, datos, sizeof datos);
  Serial.print("Dirección 0:");
  for (uint8_t b : datos) Serial.printf(" %02X", b);
  Serial.println();
  delay(2000);
}
