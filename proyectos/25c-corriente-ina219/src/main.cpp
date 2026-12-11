// Capítulo 25 — Corriente de arranque del motor medida con un INA219.
// El INA219 va en el lado alto, entre la fuente del motor y VM del
// controlador. Dos ensayos, cada uno de 1,5 s con muestras cada 2 ms:
//   1) arranque en escalón al 50 %;  2) arranque en rampa de 0,5 s.
// Se guardan en memoria y luego se imprimen como CSV:
//   ensayo,t_ms,ciclo,corriente_mA,tension_V
// Escribe «r» en el monitor serie para repetir.
#include <Arduino.h>
#include <Wire.h>
#include <Adafruit_INA219.h>
#include "puente_h.h"

#if CONFIG_IDF_TARGET_ESP32
constexpr int PIN_IN1 = 18, PIN_IN2 = 19;  // AIN1, AIN2 del puente
constexpr int PIN_SDA = 21, PIN_SCL = 22;  // bus I2C del INA219
#elif CONFIG_IDF_TARGET_ESP32H2
constexpr int PIN_IN1 = 10, PIN_IN2 = 11;
constexpr int PIN_SDA = 12, PIN_SCL = 22;
#elif CONFIG_IDF_TARGET_ESP32C6
constexpr int PIN_IN1 = 18, PIN_IN2 = 19;
constexpr int PIN_SDA = 23, PIN_SCL = 22;
#else  // ESP32-S3
constexpr int PIN_IN1 = 4, PIN_IN2 = 5;
constexpr int PIN_SDA = 8, PIN_SCL = 9;
#endif

constexpr float CICLO = 0.5f;            // ciclo final de los ensayos
constexpr uint32_t PERIODO_MS = 2;       // una muestra cada 2 ms
constexpr uint32_t MUESTRAS = 750;       // 1,5 s
constexpr uint32_t RAMPA_MS = 500;       // duración de la rampa

struct Muestra {
  float ciclo, corriente_mA, tension_V;
};
Muestra datos[MUESTRAS];
Adafruit_INA219 ina;
PuenteH puente;

// Un ensayo: ciclo en escalón (rampaMs = 0) o en rampa, y registro.
void ensayo(int numero, uint32_t rampaMs) {
  puente.frenar();
  delay(1000);                           // parte del reposo
  const uint32_t t0 = millis();
  uint32_t siguiente = t0;
  for (uint32_t n = 0; n < MUESTRAS; n++) {
    while (millis() < siguiente) {}      // espera activa: ritmo fijo
    siguiente += PERIODO_MS;
    const uint32_t t = millis() - t0;
    float c = CICLO;
    if (rampaMs > 0 && t < rampaMs) c = CICLO * t / rampaMs;
    puente.fijar(c);
    datos[n] = {c, ina.getCurrent_mA(), ina.getBusVoltage_V()};
  }
  puente.frenar();
  for (uint32_t n = 0; n < MUESTRAS; n++) {
    Serial.printf("%d,%lu,%.3f,%.1f,%.3f\n", numero,
                  (unsigned long)(n * PERIODO_MS), datos[n].ciclo,
                  datos[n].corriente_mA, datos[n].tension_V);
  }
}

void ensayos() {
  Serial.println("ensayo,t_ms,ciclo,corriente_mA,tension_V");
  ensayo(1, 0);          // escalón
  ensayo(2, RAMPA_MS);   // rampa
  puente.ruedaLibre();
  Serial.println("# fin; escribe r para repetir");
}

void setup() {
  Serial.begin(115200);
  delay(1500);
  puente.iniciar(PIN_IN1, PIN_IN2, 20000);
  Wire.begin(PIN_SDA, PIN_SCL, 400000);
  if (!ina.begin(&Wire)) {
    Serial.println("# No encuentro el INA219 en 0x40");
    while (true) delay(1000);
  }
  ina.setCalibration_32V_2A();  // ±320 mV: ±3,2 A con 0,1 ohm
  ensayos();
}

void loop() {
  if (Serial.available() && Serial.read() == 'r') ensayos();
}
