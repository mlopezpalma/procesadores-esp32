// Capítulo 20, proyecto f — Dos luxómetros midiendo la misma luz.
// BH1750 (0x23) en modo continuo de alta resolución y VEML7700
// (0x10) con ganancia y tiempo de integración automáticos y la
// corrección no lineal de Vishay. Cada segundo imprime los dos
// valores y su cociente, y la resolución (lx/cuenta) que da la
// hoja de datos para la ganancia y el tiempo que eligió la biblioteca.
#include <Adafruit_VEML7700.h>
#include <Arduino.h>
#include <BH1750.h>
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
constexpr uint8_t DIR_BH1750 = 0x23;   // ADDR a GND (0x5C a 3V3)

BH1750 bh;
Adafruit_VEML7700 veml;
bool hayBh = false, hayVeml = false;

void setup() {
  Serial.begin(115200);
  delay(1500);
  Wire.begin(PIN_SDA, PIN_SCL, 100000);
  hayBh = bh.begin(BH1750::CONTINUOUS_HIGH_RES_MODE, DIR_BH1750,
                   &Wire);
  hayVeml = veml.begin(&Wire);
  Serial.printf("BH1750 %s, VEML7700 %s\n", hayBh ? "sí" : "NO",
                hayVeml ? "sí" : "NO");
  Serial.println("ms,BH1750_lx,VEML7700_lx,cociente,VEML_lx_cuenta");
}

void loop() {
  static uint32_t tAnterior = 0;
  if (millis() - tAnterior < 1000) return;
  tAnterior = millis();
  // BH1750: cuentas / 1,2 (lo hace la biblioteca); -1 si hay error
  float luxBh = hayBh ? bh.readLightLevel() : NAN;
  // VEML7700: ajusta ganancia y tiempo hasta tener 100-10000 cuentas
  float luxVeml = hayVeml ? veml.readLux(VEML_LUX_AUTO) : NAN;
  // lx/cuenta según la hoja (rev. 1.8): 0,0042·(800/T)·(2/G)
  float res = hayVeml ? 0.0042f * (800.0f /
                        veml.getIntegrationTimeValue()) *
                        (2.0f / veml.getGainValue()) : NAN;
  Serial.printf("%lu,%.1f,%.2f,%.3f,%.4f\n",
                (unsigned long)tAnterior, luxBh, luxVeml,
                luxVeml / luxBh, res);
}
