// Capítulo 23, proyecto h — Tensión, corriente, potencia y energía
// con el INA219 (dirección 0x40 con A0 y A1 a GND).
// El INA219 mide la caída en una resistencia «shunt» de 0,1 Ω (la
// del módulo de Adafruit) y la tensión del lado de la carga. El
// programa compara su corriente con la calculada a mano (V/R) e
// integra la energía consumida en mWh.
#include <Adafruit_INA219.h>
#include <Arduino.h>
#include <Wire.h>
#include "pines_i2c.h"

constexpr float R_SHUNT = 0.1f;       // Ω, mira la tuya («R100»)
constexpr uint32_t PERIODO_MS = 500;

Adafruit_INA219 ina(0x40);
float energia_mWh = 0;
uint32_t ultimo = 0;

void setup() {
  Serial.begin(115200);
  delay(1500);
  Wire.begin(PIN_SDA, PIN_SCL, 400000);
  if (!ina.begin(&Wire)) {
    Serial.println("INA219 no encontrado en 0x40");
    while (true) delay(1000);
  }
  // Calibración de la biblioteca: bus de 32 V, ±320 mV de shunt
  // (hasta 3,2 A con 0,1 Ω) y LSB de corriente de 0,1 mA.
  ina.setCalibration_32V_2A();
  ultimo = millis();
}

void loop() {
  if (millis() - ultimo < PERIODO_MS) return;
  float dt_h = (millis() - ultimo) / 3600000.0f;
  ultimo = millis();
  float vShunt = ina.getShuntVoltage_mV();  // caída en la shunt
  float vBus = ina.getBusVoltage_V();       // de IN- a GND
  float i = ina.getCurrent_mA();
  float p = ina.getPower_mW();
  float iAMano = vShunt / R_SHUNT;          // mV / Ω = mA
  energia_mWh += p * dt_h;
  Serial.printf("Bus %.3f V  Shunt %.2f mV  I %.1f mA "
                "(a mano %.1f)  P %.0f mW  E %.3f mWh\n",
                vBus, vShunt, i, iAMano, p, energia_mWh);
}
