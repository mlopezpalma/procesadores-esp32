// Capítulo 37 — Termostato con LVGL 9 en el CYD. La habitación se
// simula (modelo de primer orden) para probar sin sensor; el
// capítulo de sensores ambientales da la lectura real.
#include <Arduino.h>
#include "lv_puerto.h"
#include "ui_termostato.h"

constexpr float T_EXTERIOR = 12.0f;  // °C fuera (SUPUESTO)
constexpr float TAU_S = 600.0f;      // s: constante de la habitación
constexpr float SUBIDA_C = 25.0f;    // °C que añadiría la caldera

float tSala = 18.0f;
bool calentando = false;

// Un paso de dt segundos: dT/dt = (T_eq − T)/τ
void simularSala(float dt) {
  const float tEq = T_EXTERIOR + (calentando ? SUBIDA_C : 0.0f);
  tSala += (tEq - tSala) * dt / TAU_S;
}

void setup() {
  Serial.begin(115200);
  lvPuertoIniciar();
  ui_termostato_crear();
}

void loop() {
  static uint32_t tPrevio = millis();
  if (millis() - tPrevio >= 1000) {   // una vez por segundo
    tPrevio += 1000;
    simularSala(10.0f);               // ×10: un minuto en 6 s
    const ajustes_t a = ui_termostato_ajustes();
    calentando = termostato_decidir(tSala, &a, calentando);
    ui_termostato_mostrar(tSala, calentando);
    Serial.printf("T %.2f  consigna %.1f  caldera %d\n", tSala,
                  a.consigna, calentando);
  }
  const uint32_t espera = lv_timer_handler();
  delay(espera < 5 ? espera : 5);
}
