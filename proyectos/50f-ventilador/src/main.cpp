// 50f — Ventilador Matter (Fan) con un MOSFET y PWM a 25 kHz.
// Cluster Fan Control: FanMode (apagado, bajo, medio, alto...) y
// PercentSetting 0..100 %. El MOSFET de canal N (puerta lógica, p.
// ej. IRLZ44N o AO3400) conmuta el negativo de un ventilador de
// 5 V; el diodo absorbe el pico inductivo al cortar.
#include <Arduino.h>
#include <Matter.h>
#include "matter_comun.h"

#if CONFIG_IDF_TARGET_ESP32S3 || CONFIG_IDF_TARGET_ESP32C3
constexpr uint8_t PIN_PWM = 4;
#elif CONFIG_IDF_TARGET_ESP32C6
constexpr uint8_t PIN_PWM = 18;
#else
constexpr uint8_t PIN_PWM = 10;     // ESP32-H2
#endif
constexpr uint32_t PWM_HZ = 25000;  // por encima del oído
constexpr uint8_t PWM_BITS = 10;    // 0..1023
constexpr uint8_t ARRANQUE = 30;    // % mínimo para que gire

MatterFan ventilador;

uint32_t ciclo(uint8_t porcentaje) {
  if (porcentaje == 0) return 0;
  // Por debajo de ARRANQUE el motor se cala: se escala a ese rango
  uint32_t util = ARRANQUE + (100 - ARRANQUE) * porcentaje / 100;
  return util * ((1u << PWM_BITS) - 1) / 100;
}

bool alCambiar(MatterFan::FanMode_t modo, uint8_t porcentaje) {
  ledcWrite(PIN_PWM, ciclo(porcentaje));
  Serial.printf("Modo %s, %u %% -> ciclo %lu/1023\n",
                MatterFan::getFanModeString(modo), porcentaje,
                (unsigned long)ciclo(porcentaje));
  return true;
}

void setup() {
  Serial.begin(115200);
  ledcAttach(PIN_PWM, PWM_HZ, PWM_BITS);
  ledcWrite(PIN_PWM, 0);
  elegirRed();
  ventilador.begin(0, MatterFan::FAN_MODE_OFF,
                   MatterFan::FAN_MODE_SEQ_OFF_LOW_MED_HIGH);
  ventilador.onChange(alCambiar);
  identidad("Ventilador 50f");
  Matter.begin();
  mostrarCodigos();
  matterWaitUntilReady();
}

void loop() {
  matterRestartIfNoFabric();
  delay(50);
}
