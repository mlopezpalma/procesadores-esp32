// Expansor CH422G: dos direcciones I2C, una para el modo y otra
// para el valor de las salidas (proyecto 36e).
#include "placa.h"
#include <Wire.h>

static uint8_t salidas = 0;

static void escribirCh422g(uint8_t bits) {
  salidas = bits;
  Wire.beginTransmission(CH422G_MODO);
  Wire.write(0x01);                      // salidas activadas
  Wire.endTransmission();
  Wire.beginTransmission(CH422G_SALIDA);
  Wire.write(bits);
  Wire.endTransmission();
}

void placaIniciar() {
  Wire.begin(SDA_I2C, SCL_I2C, 400000);
  const uint8_t base = (1 << EXIO_BL) | (1 << EXIO_LCD_RST) |
                       (1 << EXIO_SD_CS);
  pinMode(TP_INT, OUTPUT);
  digitalWrite(TP_INT, LOW);             // INT bajo: GT911 en 0x5D
  escribirCh422g(base);                  // RESET del táctil a 0
  delay(100);                            // solo en el arranque
  escribirCh422g(base | (1 << EXIO_TP_RST));
  delay(10);
  pinMode(TP_INT, INPUT);
  delay(50);
}

void placaLuz(bool encendida) {
  const uint8_t bl = 1 << EXIO_BL;
  escribirCh422g(encendida ? (salidas | bl) : (salidas & ~bl));
}
