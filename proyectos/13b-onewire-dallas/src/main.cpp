// 13b: el mismo bus con las bibliotecas OneWire y DallasTemperature.
// Enumera los sensores, fija 12 bits y lee todos sin bloquear:
// lanza la conversión y vuelve a por los datos 750 ms después.
#include <Arduino.h>
#include <OneWire.h>
#include <DallasTemperature.h>

#if CONFIG_IDF_TARGET_ESP32C6
constexpr uint8_t PIN_DQ = 6;  // DQ con pull-up de 4,7 kΩ
#else
constexpr uint8_t PIN_DQ = 4;
#endif
constexpr uint8_t RESOLUCION = 12;  // bits: 9, 10, 11 o 12

OneWire bus(PIN_DQ);
DallasTemperature sensores(&bus);
uint32_t tPeticion = 0;
uint32_t tEspera = 0;

void setup() {
  Serial.begin(115200);
  delay(500);
  sensores.begin();
  sensores.setResolution(RESOLUCION);
  sensores.setWaitForConversion(false);  // no bloquea 750 ms
  int n = sensores.getDeviceCount();
  Serial.printf("%d sensores; parásitos: %s\n", n,
                sensores.isParasitePowerMode() ? "sí" : "no");
  DeviceAddress rom;
  for (int i = 0; i < n; i++) {
    if (!sensores.getAddress(rom, i)) continue;
    Serial.printf("  %d: ", i);
    for (int k = 0; k < 8; k++) Serial.printf("%02X ", rom[k]);
    Serial.println();
  }
  tEspera = sensores.millisToWaitForConversion(RESOLUCION);
  sensores.requestTemperatures();
  tPeticion = millis();
}

void loop() {
  if (millis() - tPeticion < tEspera) return;
  int n = sensores.getDeviceCount();
  for (int i = 0; i < n; i++) {
    float t = sensores.getTempCByIndex(i);
    if (t == DEVICE_DISCONNECTED_C)
      Serial.printf("%d: sin respuesta  ", i);
    else
      Serial.printf("%d: %.4f °C  ", i, t);
  }
  Serial.printf("(espera %lu ms)\n", (unsigned long)tEspera);
  sensores.requestTemperatures();
  tPeticion = millis();
}
