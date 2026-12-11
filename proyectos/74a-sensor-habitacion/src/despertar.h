// Cómo y por qué despierta el sensor 74a: por tiempo (informe
// periódico) o porque cambió el contacto de la ventana (EXT1).
#pragma once
#include <Arduino.h>
#include <esp_sleep.h>

#include "config.h"
#include "pines.h"

inline bool porVentana() {
  return esp_sleep_get_wakeup_cause() == ESP_SLEEP_WAKEUP_EXT1;
}

// Duerme hasta el próximo informe o hasta que el contacto cambie.
// EXT1 despierta por nivel, no por flanco: se pide el nivel
// contrario al de ahora, así cualquier cambio despierta.
[[noreturn]] inline void dormir() {
  const bool abierta = digitalRead(PIN_CONTACTO) == HIGH;
  esp_sleep_enable_ext1_wakeup_io(1ULL << PIN_CONTACTO,
      abierta ? ESP_EXT1_WAKEUP_ANY_LOW : ESP_EXT1_WAKEUP_ANY_HIGH);
  esp_sleep_enable_timer_wakeup((uint64_t)PERIODO_S * 1000000ULL);
  Serial.printf("despierto %lu ms; a dormir\n", millis());
  Serial.flush();
  esp_deep_sleep_start();
}
