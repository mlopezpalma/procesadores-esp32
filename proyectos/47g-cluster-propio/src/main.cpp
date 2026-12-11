// Capítulo 47 — Contador de pulsos (p. ej. un contador de agua con
// salida reed) que publica en Zigbee un cluster propio, 0xFC10. Es un
// router enchufado: cuenta siempre y reenvía tráfico de otros nodos.
#include <Arduino.h>
#ifndef ZIGBEE_MODE_ZCZR
#error "Compila con -DZIGBEE_MODE_ZCZR y la partición zigbee_zczr.csv"
#endif
#include "contador.h"

// reed del contador a GND, pull-up interno
constexpr uint8_t PIN_PULSOS = 2;
// BOOT: simula un pulso (para probar sin contador)
constexpr uint8_t PIN_BOTON = 9;
constexpr uint32_t ANTIRREBOTE_US = 20000;

ContadorZigbee contador(1);
volatile uint32_t pulsos = 0;
volatile uint32_t ultimoPulsoUs = 0;

void IRAM_ATTR alPulso() {  // flanco de bajada del reed
  uint32_t ahora = micros();
  if (ahora - ultimoPulsoUs > ANTIRREBOTE_US) {
    pulsos++;
    ultimoPulsoUs = ahora;
  }
}

void ponerACero() {
  noInterrupts();
  pulsos = 0;
  interrupts();
  Serial.println("Contador a cero por orden de la red");
}

void setup() {
  Serial.begin(115200);
  pinMode(PIN_PULSOS, INPUT_PULLUP);
  pinMode(PIN_BOTON, INPUT_PULLUP);
  attachInterrupt(PIN_PULSOS, alPulso, FALLING);
  // así lo reconoce el converter
  contador.setManufacturerAndModel("LibroESP32", "LibroContador");
  contador.alPonerACero(ponerACero);
  Zigbee.addEndpoint(&contador);
  if (!Zigbee.begin(ZIGBEE_ROUTER)) ESP.restart();
  Serial.print("Buscando red");
  while (!Zigbee.connected()) {
    Serial.print('.');
    delay(100);
  }
  Serial.println("\nContador en la red (cluster 0xFC10)");
}

void loop() {
  static uint32_t enviados = UINT32_MAX;
  static uint32_t ultimoInforme = 0;
  uint32_t n = pulsos;
  bool toca = millis() - ultimoInforme >= contador.periodo() * 1000UL;
  // como mucho un informe por segundo
  bool pronto = millis() - ultimoInforme < 1000;
  // al cambiar, y siempre cada «periodo»
  if (toca || (n != enviados && !pronto)) {
    contador.ponerPulsos(n);
    contador.informar();
    enviados = n;
    ultimoInforme = millis();
    Serial.printf("pulsos = %lu (periodo %u s)\n", n,
                  contador.periodo());
  }
  if (digitalRead(PIN_BOTON) == LOW) {
    pulsos++;
    while (digitalRead(PIN_BOTON) == LOW) delay(10);
  }
  delay(10);
}
