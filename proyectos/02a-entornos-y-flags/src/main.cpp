// Capítulo 2 — Un mismo programa para seis placas.
// El pin del LED, la versión y el nombre del entorno llegan desde
// platformio.ini como macros (build_flags). El LED «respira» con el
// periférico LEDC usando la API del núcleo 3.x.
#include <Arduino.h>

#ifndef PIN_LED
#error "Define PIN_LED en build_flags del entorno"
#endif

constexpr uint8_t LED = PIN_LED;        // LED externo con 330 Ω a GND
constexpr uint32_t FREC_PWM = 5000;     // Hz
constexpr uint8_t BITS_PWM = 10;        // resolución: 0…1023
constexpr uint32_t MAXIMO = (1u << BITS_PWM) - 1;
constexpr uint32_t PERIODO_LOG = 2000;  // ms entre mensajes

uint32_t ultimoLog = 0;

void setup() {
  Serial.begin(115200);
  delay(1500);
  Serial.printf("Firmware %s, entorno %s, LED en GPIO%u\n",
                VERSION_FIRMWARE, ENTORNO, LED);
  if (!ledcAttach(LED, FREC_PWM, BITS_PWM)) {  // 3.x: pin, Hz, bits
    log_e("No se pudo asignar LEDC al GPIO%u", LED);
  }
  log_i("Nivel de log: %d", CORE_DEBUG_LEVEL);
}

void loop() {
  // Rampa triangular de 2 s: sube en 1 s y baja en 1 s
  const uint32_t t = millis() % 2000;
  const uint32_t fase = t < 1000 ? t : 2000 - t;
  const uint32_t duty = fase * MAXIMO / 1000;
  ledcWrite(LED, duty);  // 3.x: se escribe al pin, no al canal

  if (millis() - ultimoLog >= PERIODO_LOG) {
    ultimoLog = millis();
    log_i("t = %lu ms, duty = %lu/%lu", (unsigned long)ultimoLog,
          (unsigned long)duty, (unsigned long)MAXIMO);
  }
  delay(5);
}
