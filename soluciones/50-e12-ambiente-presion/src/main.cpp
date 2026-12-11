// Ejercicio 50.12 — 50d con un tercer endpoint: presión (hPa).
// Base: 50d — Sensor Matter de temperatura y humedad con un BME280.
// Endpoint 1: Temperature Sensor (MeasuredValue en centésimas de °C,
// int16). Endpoint 2: Humidity Sensor (centésimas de %HR, uint16).
// Lee el BME280 cada 30 s en modo forzado y actualiza los atributos;
// los controladores suscritos reciben el informe sin preguntar.
#include <Adafruit_BME280.h>
#include <Arduino.h>
#include <Matter.h>
#include <Wire.h>
#include "matter_comun.h"

// Pines I2C por variante, los mismos de los capítulos 11 y 20
#if CONFIG_IDF_TARGET_ESP32S3
constexpr int PIN_SDA = 8, PIN_SCL = 9;
#elif CONFIG_IDF_TARGET_ESP32C3 || CONFIG_IDF_TARGET_ESP32C6
constexpr int PIN_SDA = 6, PIN_SCL = 7;
#else
constexpr int PIN_SDA = 12, PIN_SCL = 22;   // ESP32-H2
#endif
constexpr uint8_t DIR_BME280 = 0x76;        // SDO a GND
constexpr uint32_t PERIODO_MS = 30000;

Adafruit_BME280 bme;
MatterTemperatureSensor temperatura;
MatterHumiditySensor humedad;
MatterPressureSensor presion;     // la biblioteca la guarda en hPa
uint32_t ultima = 0;
bool hayBme = false;

void medir() {
  if (!hayBme || !bme.takeForcedMeasurement()) {
    Serial.println("BME280 sin respuesta");
    return;
  }
  float t = bme.readTemperature();
  float hr = bme.readHumidity();
  float hpa = bme.readPressure() / 100.0f;   // Pa -> hPa
  temperatura.setTemperature(t);   // en centésimas, int16
  humedad.setHumidity(hr);         // en centésimas, uint16
  presion.setPressure(hpa);
  Serial.printf("T=%.2f °C  HR=%.2f %%  p=%.1f hPa\n", t, hr, hpa);
}

void setup() {
  Serial.begin(115200);
  Wire.begin(PIN_SDA, PIN_SCL, 100000);
  hayBme = bme.begin(DIR_BME280, &Wire);
  if (hayBme) {
    bme.setSampling(Adafruit_BME280::MODE_FORCED,
                    Adafruit_BME280::SAMPLING_X1,   // temperatura
                    Adafruit_BME280::SAMPLING_X1,   // presión
                    Adafruit_BME280::SAMPLING_X1,   // humedad
                    Adafruit_BME280::FILTER_OFF);
  }
  elegirRed();
  temperatura.begin(20.0);
  humedad.begin(50.0);
  presion.begin(1013.0);
  identidad("Ambiente 50d");
  Matter.begin();
  mostrarCodigos();
  matterWaitUntilReady();
}

void loop() {
  matterRestartIfNoFabric();
  if (ultima == 0 || millis() - ultima >= PERIODO_MS) {
    ultima = millis();
    medir();
  }
  delay(50);
}
