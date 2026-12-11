// 50g — Termostato Matter de calefacción: BME280 y relé de caldera.
// Cluster Thermostat, secuencia «solo calefacción». El controlador
// fija el modo (apagado o calor) y la consigna; el ESP32 mide cada
// 10 s, informa LocalTemperature y enciende el relé con histéresis:
//   enciende si T < consigna - H;  apaga si T > consigna + H.
#include <Adafruit_BME280.h>
#include <Arduino.h>
#include <Matter.h>
#include <Wire.h>
#include "matter_comun.h"

#if CONFIG_IDF_TARGET_ESP32S3
constexpr int PIN_SDA = 8, PIN_SCL = 9;
constexpr uint8_t PIN_RELE = 5;
#elif CONFIG_IDF_TARGET_ESP32C3
constexpr int PIN_SDA = 6, PIN_SCL = 7;
constexpr uint8_t PIN_RELE = 5;
#elif CONFIG_IDF_TARGET_ESP32C6
constexpr int PIN_SDA = 6, PIN_SCL = 7;
constexpr uint8_t PIN_RELE = 19;
#else
constexpr int PIN_SDA = 12, PIN_SCL = 22;   // ESP32-H2
constexpr uint8_t PIN_RELE = 11;
#endif
constexpr uint8_t DIR_BME280 = 0x76;
constexpr float HISTERESIS = 0.3;           // °C a cada lado
constexpr uint32_t PERIODO_MS = 10000;

Adafruit_BME280 bme;
MatterThermostat termostato;
bool caldera = false;
uint32_t ultima = 0;
volatile bool recalcular = false;   // lo pone la tarea de Matter

void controlar(float t) {
  bool calor = termostato.getMode() ==
               MatterThermostat::THERMOSTAT_MODE_HEAT;
  float consigna = termostato.getHeatingSetpoint();
  if (!calor) {
    caldera = false;
  } else if (t < consigna - HISTERESIS) {
    caldera = true;
  } else if (t > consigna + HISTERESIS) {
    caldera = false;
  }                       // entre medias: no cambia (histéresis)
  digitalWrite(PIN_RELE, caldera ? HIGH : LOW);
  Serial.printf("T=%.2f consigna=%.1f modo=%s caldera=%d\n", t,
                consigna, calor ? "calor" : "apagado", caldera);
}

void setup() {
  Serial.begin(115200);
  pinMode(PIN_RELE, OUTPUT);
  digitalWrite(PIN_RELE, LOW);
  Wire.begin(PIN_SDA, PIN_SCL, 100000);
  if (!bme.begin(DIR_BME280, &Wire)) Serial.println("Sin BME280");
  elegirRed();
  termostato.begin(MatterThermostat::THERMOSTAT_SEQ_OP_HEATING);
  termostato.onChange([]() {       // modo o consigna nuevos:
    recalcular = true;             // solo se anota; loop() actúa
    return true;
  });
  identidad("Termostato 50g");
  Matter.begin();
  mostrarCodigos();
  matterWaitUntilReady();
  termostato.setMode(MatterThermostat::THERMOSTAT_MODE_HEAT);
  termostato.setHeatingSetpoint(20.0);
}

void loop() {
  matterRestartIfNoFabric();
  if (recalcular || ultima == 0 || millis() - ultima >= PERIODO_MS) {
    recalcular = false;
    ultima = millis();
    float t = bme.readTemperature();        // modo normal del BME280
    if (!isnan(t)) {
      termostato.setLocalTemperature(t);
      controlar(t);
    }
  }
  delay(50);
}
