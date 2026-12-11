// Capítulo 20, proyecto b — BME280 en modo forzado.
// Mide temperatura, humedad y presión, y calcula el punto de rocío
// (fórmula de Magnus) y la altitud barométrica. Por defecto usa la
// configuración «weather monitoring» de Bosch: una medida forzada
// por minuto, sobremuestreo x1 y sin filtro. Órdenes por el monitor:
//   f  modo forzado, una medida por minuto (poco autocalentamiento)
//   r  modo forzado, una medida por segundo
//   n  modo normal continuo con x16 (el peor caso de consumo)
//   p1013.2  presión al nivel del mar en hPa, para la altitud
#include <Adafruit_BME280.h>
#include <Arduino.h>
#include <Wire.h>

// Pines I2C por variante, los mismos del capítulo 11
#if CONFIG_IDF_TARGET_ESP32
constexpr int PIN_SDA = 21, PIN_SCL = 22;
#elif CONFIG_IDF_TARGET_ESP32S2 || CONFIG_IDF_TARGET_ESP32S3
constexpr int PIN_SDA = 8, PIN_SCL = 9;
#elif CONFIG_IDF_TARGET_ESP32C3 || CONFIG_IDF_TARGET_ESP32C6
constexpr int PIN_SDA = 6, PIN_SCL = 7;   // 8 y 9 son de arranque
#elif CONFIG_IDF_TARGET_ESP32H2
constexpr int PIN_SDA = 12, PIN_SCL = 22;
#endif
constexpr uint8_t DIR_BME280 = 0x76;      // SDO a GND (0x77 a 3V3)

Adafruit_BME280 bme;
bool forzado = true;
uint32_t periodoMs = 60000;
float p0hPa = 1013.25f;   // presión de referencia al nivel del mar

// Punto de rocío con Magnus (constantes de Sensirion, -45..60 °C)
float puntoRocio(float t, float hr) {
  const float a = 17.62f, b = 243.12f;
  float g = logf(hr / 100.0f) + a * t / (b + t);
  return b * g / (a - g);
}

// Fórmula barométrica internacional (atmósfera estándar)
float altitud(float phPa) {
  return 44330.0f * (1.0f - powf(phPa / p0hPa, 1.0f / 5.255f));
}

void configurar(bool modoForzado) {
  forzado = modoForzado;
  if (forzado) {
    bme.setSampling(Adafruit_BME280::MODE_FORCED,
                    Adafruit_BME280::SAMPLING_X1,   // temperatura
                    Adafruit_BME280::SAMPLING_X1,   // presión
                    Adafruit_BME280::SAMPLING_X1,   // humedad
                    Adafruit_BME280::FILTER_OFF);
  } else {
    bme.setSampling(Adafruit_BME280::MODE_NORMAL,
                    Adafruit_BME280::SAMPLING_X16,
                    Adafruit_BME280::SAMPLING_X16,
                    Adafruit_BME280::SAMPLING_X16,
                    Adafruit_BME280::FILTER_X16,
                    Adafruit_BME280::STANDBY_MS_0_5);
  }
  Serial.printf("# modo %s, una línea cada %lu ms\n",
                forzado ? "forzado" : "normal x16",
                (unsigned long)periodoMs);
}

void atenderOrdenes() {
  if (!Serial.available()) return;
  char c = Serial.read();
  if (c == 'f') { periodoMs = 60000; configurar(true); }
  if (c == 'r') { periodoMs = 1000; configurar(true); }
  if (c == 'n') { periodoMs = 1000; configurar(false); }
  if (c == 'p') {
    float p = Serial.parseFloat();
    if (p > 800 && p < 1100) p0hPa = p;
    Serial.printf("# p0 = %.2f hPa\n", p0hPa);
  }
}

void setup() {
  Serial.begin(115200);
  delay(1500);
  Wire.begin(PIN_SDA, PIN_SCL, 100000);
  if (!bme.begin(DIR_BME280, &Wire)) {
    Serial.println("BME280: no contesta (¿0x77?, ¿es un BMP280?)");
    while (true) delay(1000);
  }
  configurar(true);
  Serial.println("ms,T_C,HR_pct,p_hPa,rocio_C,altitud_m");
}

void loop() {
  static uint32_t tAnterior = 0;
  atenderOrdenes();
  uint32_t ahora = millis();
  if (ahora - tAnterior < periodoMs && tAnterior != 0) return;
  tAnterior = ahora;
  // En modo forzado el sensor hace una medida y vuelve a dormir
  if (forzado && !bme.takeForcedMeasurement()) {
    Serial.println("# medida forzada fallida");
    return;
  }
  float t = bme.readTemperature();          // °C
  float hr = bme.readHumidity();            // %HR
  float p = bme.readPressure() / 100.0f;    // Pa -> hPa
  Serial.printf("%lu,%.2f,%.1f,%.2f,%.1f,%.1f\n",
                (unsigned long)ahora, t, hr, p, puntoRocio(t, hr),
                altitud(p));
}
