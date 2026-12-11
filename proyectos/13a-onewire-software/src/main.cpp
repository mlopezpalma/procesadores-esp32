// 13a: 1-Wire hecho a mano. Busca todos los DS18B20 del bus,
// comprueba el CRC-8 de cada ROM, lanza una conversión para todos
// a la vez y lee la temperatura de cada uno con su ROM.
#include <Arduino.h>
#include "onewire_sw.h"

// Pin de datos DQ (con pull-up de 4,7 kΩ a 3,3 V)
#if CONFIG_IDF_TARGET_ESP32C6
constexpr gpio_num_t PIN_DQ = GPIO_NUM_6;  // el 4 es de arranque
#else
constexpr gpio_num_t PIN_DQ = GPIO_NUM_4;
#endif
constexpr int MAX_SENSORES = 8;
constexpr uint32_t T_CONVERSION_MS = 750;  // 12 bits, hoja de datos

OneWireSW bus(PIN_DQ);
uint8_t roms[MAX_SENSORES][8];
int nSensores = 0;

void imprimirRom(const uint8_t rom[8]) {
  for (int k = 0; k < 8; k++) Serial.printf("%02X ", rom[k]);
}

void buscarSensores() {
  nSensores = 0;
  uint8_t rom[8];
  bus.reiniciarBusqueda();
  while (nSensores < MAX_SENSORES && bus.buscar(rom)) {
    bool crcBien = OneWireSW::crc8(rom, 7) == rom[7];
    Serial.print("  ROM ");
    imprimirRom(rom);
    Serial.printf(" familia 0x%02X  CRC %s\n", rom[0],
                  crcBien ? "bien" : "MAL");
    if (crcBien && rom[0] == 0x28) memcpy(roms[nSensores++], rom, 8);
  }
  Serial.printf("%d DS18B20 en el bus\n", nSensores);
}

// Lee el scratchpad (9 bytes) de un sensor; false si el CRC falla
bool leerScratchpad(const uint8_t rom[8], uint8_t sp[9]) {
  if (!bus.reset()) return false;
  bus.elegir(rom);
  bus.escribir(0xBE);  // leer scratchpad
  for (int k = 0; k < 9; k++) sp[k] = bus.leer();
  return OneWireSW::crc8(sp, 8) == sp[8];
}

void setup() {
  Serial.begin(115200);
  delay(500);
  bus.begin();
  Serial.printf("1-Wire por software en GPIO%d\n", PIN_DQ);
  if (!bus.reset()) Serial.println("Nadie responde al reinicio");
  buscarSensores();
}

void loop() {
  static uint32_t tInicio = 0;
  static bool convirtiendo = false;
  if (!convirtiendo) {
    if (!bus.reset()) {
      Serial.println("Sin presencia: revisa DQ y la pull-up");
      delay(1000);
      return;
    }
    bus.escribir(0xCC);  // saltar ROM: la orden va a todos
    bus.escribir(0x44);  // convertir T
    tInicio = millis();
    convirtiendo = true;
    return;
  }
  if (millis() - tInicio < T_CONVERSION_MS) return;
  convirtiendo = false;
  for (int s = 0; s < nSensores; s++) {
    uint8_t sp[9];
    bool bien = leerScratchpad(roms[s], sp);
    int16_t bruto = (int16_t)(sp[1] << 8 | sp[0]);  // 1/16 °C
    Serial.printf("Sensor %d: ", s);
    if (bien) Serial.printf("%.4f °C\n", bruto / 16.0f);
    else Serial.println("CRC del scratchpad mal");
  }
  delay(1000);
}
