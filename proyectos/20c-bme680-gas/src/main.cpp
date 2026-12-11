// Capítulo 20, proyecto c — BME680: el sensor de gas con calefactor.
// Cada 3 s calienta la capa de óxido metálico a 300 °C durante
// 100 ms (el ejemplo de la hoja de datos) y lee su resistencia.
// La lectura es asíncrona: se pide, se sigue trabajando y se recoge
// al acabar. No calcula el índice IAQ
// (eso lo hace la biblioteca BSEC2 de Bosch, binaria); da la razón
// R/Rref frente a la resistencia más alta vista en aire limpio.
// Órdenes: 'b' toma la lectura actual como referencia de aire limpio.
#include <Adafruit_BME680.h>
#include <Arduino.h>
#include <Wire.h>

#if CONFIG_IDF_TARGET_ESP32
constexpr int PIN_SDA = 21, PIN_SCL = 22;
#elif CONFIG_IDF_TARGET_ESP32S2 || CONFIG_IDF_TARGET_ESP32S3
constexpr int PIN_SDA = 8, PIN_SCL = 9;
#elif CONFIG_IDF_TARGET_ESP32C3 || CONFIG_IDF_TARGET_ESP32C6
constexpr int PIN_SDA = 6, PIN_SCL = 7;
#elif CONFIG_IDF_TARGET_ESP32H2
constexpr int PIN_SDA = 12, PIN_SCL = 22;
#endif
constexpr uint8_t DIR_BME680 = 0x77;     // SDO a 3V3 (0x76 a GND)
constexpr uint16_t T_CALEFACTOR_C = 300; // temperatura del calefactor
constexpr uint16_t T_CALOR_MS = 100;     // tiempo de calentamiento
constexpr uint32_t PERIODO_MS = 3000;

Adafruit_BME680 bme;
float rRef = 0;           // resistencia de referencia (aire limpio)
bool midiendo = false;

void setup() {
  Serial.begin(115200);
  delay(1500);
  Wire.begin(PIN_SDA, PIN_SCL, 100000);
  if (!bme.begin(DIR_BME680)) {
    Serial.println("BME680: no contesta (¿0x76?)");
    while (true) delay(1000);
  }
  bme.setTemperatureOversampling(BME680_OS_2X);
  bme.setHumidityOversampling(BME680_OS_2X);
  bme.setPressureOversampling(BME680_OS_4X);
  bme.setIIRFilterSize(BME680_FILTER_SIZE_3);
  bme.setGasHeater(T_CALEFACTOR_C, T_CALOR_MS);
  Serial.println("ms,T_C,HR_pct,p_hPa,Rgas_kohm,R_sobre_Rref");
}

void loop() {
  static uint32_t tInicio = 0;
  uint32_t ahora = millis();
  if (Serial.available() && Serial.read() == 'b') {
    rRef = bme.gas_resistance;              // la última leída
    Serial.printf("# referencia: %.1f kΩ\n", rRef / 1000.0f);
  }
  if (!midiendo && ahora - tInicio >= PERIODO_MS) {
    tInicio = ahora;
    if (bme.beginReading() == 0) {
      Serial.println("# no se pudo empezar la medida");
      return;
    }
    midiendo = true;
  }
  // remainingReadingMillis() llega a 0 cuando la medida ha terminado
  if (midiendo && bme.remainingReadingMillis() == 0) {
    midiendo = false;
    if (!bme.endReading()) return;
    float r = bme.gas_resistance;           // ohmios
    if (r > rRef && millis() > 30UL * 60 * 1000) rRef = r;
    Serial.printf("%lu,%.2f,%.1f,%.2f,%.1f,%.2f\n",
                  (unsigned long)ahora, bme.temperature, bme.humidity,
                  bme.pressure / 100.0f, r / 1000.0f,
                  rRef > 0 ? r / rRef : NAN);
  }
}
