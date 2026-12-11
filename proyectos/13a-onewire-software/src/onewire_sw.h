// 1-Wire por software: reinicio, ranuras, búsqueda de ROM y CRC-8.
// Tiempos de la nota de aplicación AN126 de Maxim (velocidad
// estándar). El pin trabaja en drenador abierto: 0 tira a masa
// y 1 suelta la línea, que sube por la pull-up de 4,7 kΩ.
#pragma once
#include <Arduino.h>
#include "driver/gpio.h"

class OneWireSW {
 public:
  // Tiempos de AN126, en µs (A..J como en la nota)
  static constexpr uint32_t A = 6, B = 64, C = 60, D = 10, E = 9,
                            F = 55, H = 480, I = 70, J = 410;

  explicit OneWireSW(gpio_num_t pin) : pin_(pin) {}

  void begin() {
    gpio_config_t c = {};
    c.pin_bit_mask = 1ULL << pin_;
    c.mode = GPIO_MODE_INPUT_OUTPUT_OD;  // drenador abierto y lectura
    c.pull_up_en = GPIO_PULLUP_DISABLE;  // pull-up externa de 4,7 kΩ
    gpio_config(&c);
    gpio_set_level(pin_, 1);
  }

  // Reinicio: true si algún esclavo responde con el pulso de presencia
  bool reset() {
    portENTER_CRITICAL(&cerrojo_);
    gpio_set_level(pin_, 0);
    esp_rom_delay_us(H);
    gpio_set_level(pin_, 1);
    esp_rom_delay_us(I);
    bool presencia = gpio_get_level(pin_) == 0;
    portEXIT_CRITICAL(&cerrojo_);
    esp_rom_delay_us(J);
    return presencia;
  }

  void escribirBit(int b) {
    portENTER_CRITICAL(&cerrojo_);
    gpio_set_level(pin_, 0);
    esp_rom_delay_us(b ? A : C);
    gpio_set_level(pin_, 1);
    portEXIT_CRITICAL(&cerrojo_);
    esp_rom_delay_us(b ? B : D);
  }

  int leerBit() {
    portENTER_CRITICAL(&cerrojo_);
    gpio_set_level(pin_, 0);
    esp_rom_delay_us(A);
    gpio_set_level(pin_, 1);
    esp_rom_delay_us(E);
    int b = gpio_get_level(pin_);  // a los 15 µs del inicio
    portEXIT_CRITICAL(&cerrojo_);
    esp_rom_delay_us(F);
    return b;
  }

  // Los bytes viajan con el bit menos significativo primero
  void escribir(uint8_t v) {
    for (int k = 0; k < 8; k++) escribirBit((v >> k) & 1);
  }

  uint8_t leer() {
    uint8_t v = 0;
    for (int k = 0; k < 8; k++) v |= leerBit() << k;
    return v;
  }

  void elegir(const uint8_t rom[8]) {  // orden 0x55 + ROM
    escribir(0x55);
    for (int k = 0; k < 8; k++) escribir(rom[k]);
  }

  // CRC-8 de Dallas/Maxim: x^8 + x^5 + x^4 + 1 (invertido: 0x8C)
  static uint8_t crc8(const uint8_t* d, size_t n) {
    uint8_t crc = 0;
    while (n--) {
      uint8_t byte = *d++;
      for (int k = 0; k < 8; k++) {
        uint8_t mezcla = (crc ^ byte) & 1;
        crc >>= 1;
        if (mezcla) crc ^= 0x8C;
        byte >>= 1;
      }
    }
    return crc;
  }

  // Búsqueda de ROM (orden 0xF0): cada llamada devuelve la ROM
  // siguiente; false cuando ya no quedan.
  void reiniciarBusqueda() { ultimaDisc_ = -1; ultimo_ = false; }

  bool buscar(uint8_t rom[8]) {
    if (ultimo_ || !reset()) return false;
    escribir(0xF0);
    int disc = -1;
    for (int k = 0; k < 64; k++) {
      int bit = leerBit();
      int comp = leerBit();
      if (bit && comp) return false;  // nadie contesta
      int sentido;
      if (bit != comp) {
        sentido = bit;  // todos los activos tienen el mismo bit
      } else if (k < ultimaDisc_) {
        sentido = (rom_[k / 8] >> (k % 8)) & 1;  // como la vez anterior
      } else {
        sentido = (k == ultimaDisc_) ? 1 : 0;
      }
      if (bit == comp && sentido == 0) disc = k;
      if (sentido) rom_[k / 8] |= 1 << (k % 8);
      else rom_[k / 8] &= ~(1 << (k % 8));
      escribirBit(sentido);  // los que no coinciden se retiran
    }
    ultimaDisc_ = disc;
    ultimo_ = disc < 0;
    memcpy(rom, rom_, 8);
    return true;
  }

 protected:
  gpio_num_t pin_;
  portMUX_TYPE cerrojo_ = portMUX_INITIALIZER_UNLOCKED;
  uint8_t rom_[8] = {};
  int ultimaDisc_ = -1;
  bool ultimo_ = false;
};
