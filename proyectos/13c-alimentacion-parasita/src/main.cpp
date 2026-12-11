// 13c: DS18B20 con alimentación parásita (VDD del sensor a GND).
// Pregunta quién se alimenta por DQ (orden 0xB4) y, durante la
// conversión, cambia el pin a push-pull a 1 (pull-up fuerte) para
// dar al sensor la corriente que la resistencia no puede darle.
// Con la orden «d» por el monitor serie se desactiva la pull-up
// fuerte para ver el fallo.
#include <Arduino.h>
#include "onewire_sw.h"

#if CONFIG_IDF_TARGET_ESP32C6
constexpr gpio_num_t PIN_DQ = GPIO_NUM_6;  // DQ con pull-up de 4,7 kΩ
#else
constexpr gpio_num_t PIN_DQ = GPIO_NUM_4;
#endif
constexpr uint32_t T_CONVERSION_MS = 750;  // 12 bits, hoja de datos

class OneWireParasita : public OneWireSW {
 public:
  using OneWireSW::OneWireSW;
  // Pull-up fuerte: el pin empuja a 3,3 V (push-pull) o vuelve
  // a drenador abierto
  void fuerte(bool activa) {
    gpio_set_level(pin_, 1);
    gpio_set_direction(pin_, activa ? GPIO_MODE_INPUT_OUTPUT
                                    : GPIO_MODE_INPUT_OUTPUT_OD);
  }
};

OneWireParasita bus(PIN_DQ);
bool usarFuerte = true;

// Orden 0xB4 tras saltar ROM: un sensor parásito baja la línea
bool hayParasitos() {
  if (!bus.reset()) return false;
  bus.escribir(0xCC);
  bus.escribir(0xB4);
  return bus.leerBit() == 0;
}

void setup() {
  Serial.begin(115200);
  delay(500);
  bus.begin();
  Serial.printf("DQ en GPIO%d\n", PIN_DQ);
  Serial.printf("Alimentación parásita: %s\n",
                hayParasitos() ? "sí" : "no (o nadie responde)");
}

void loop() {
  if (Serial.available() && Serial.read() == 'd') {
    usarFuerte = !usarFuerte;
    Serial.printf("Pull-up fuerte %s\n", usarFuerte ? "SÍ" : "NO");
  }
  if (!bus.reset()) {
    Serial.println("Sin presencia");
    delay(1000);
    return;
  }
  bus.escribir(0xCC);
  // la hoja de datos pide la pull-up fuerte como mucho 10 µs
  // después de la orden: se activa justo al terminar el byte
  bus.escribir(0x44);
  if (usarFuerte) bus.fuerte(true);
  uint32_t t0 = millis();
  while (millis() - t0 < T_CONVERSION_MS) {
    delay(10);  // en la conversión no puede haber tráfico en el bus
  }
  bus.fuerte(false);

  uint8_t sp[9];
  bus.reset();
  bus.escribir(0xCC);
  bus.escribir(0xBE);
  for (int k = 0; k < 9; k++) sp[k] = bus.leer();
  bool bien = OneWireSW::crc8(sp, 8) == sp[8];
  int16_t bruto = (int16_t)(sp[1] << 8 | sp[0]);
  Serial.printf("%s  %.4f °C  (bruto 0x%04X)\n",
                bien ? "CRC bien" : "CRC MAL", bruto / 16.0f,
                (uint16_t)bruto);
  if (bien && bruto == 0x0550)
    Serial.println("  85 °C: valor de arranque, no hubo conversión");
  delay(1000);
}
