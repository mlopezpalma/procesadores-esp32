// Capítulo 74 — Luz 74b: luz regulable Zigbee que además es router.
// Funciona sin red (el botón la enciende y la apaga), recuerda su
// estado tras un corte de luz y lo publica al unirse. Las órdenes le
// llegan de Zigbee2MQTT o, por enlace directo, del interruptor 74c.
#include <Arduino.h>
#ifndef ZIGBEE_MODE_ZCZR
#error "Compila con -DZIGBEE_MODE_ZCZR y la partición zigbee_zczr.csv"
#endif
#include "Zigbee.h"
#include "config.h"
#include "pines.h"
#include "salida.h"

ZigbeeDimmableLight luz(EP_LUZ);
bool estado;
uint8_t nivel;

void alCambiar(bool e, uint8_t n) {   // orden de la red o del botón
  estado = e;
  nivel = n;
  salida::aplicar(e, n);
}

void setup() {
  Serial.begin(115200);
  pinMode(PIN_BOTON, INPUT_PULLUP);
  salida::iniciar(estado, nivel);     // antes que la red: luz ya
  luz.setManufacturerAndModel("LibroESP32", "LibroLuz73b");
  luz.onLightChange(alCambiar);
  Zigbee.addEndpoint(&luz);
  if (!Zigbee.begin(ZIGBEE_ROUTER)) {  // router: siempre escucha
    Serial.println("Zigbee no arranca; reinicio");
    ESP.restart();
  }
}

void loop() {
  static bool sincronizada = false;
  if (Zigbee.connected() && !sincronizada) {
    luz.setLight(estado, nivel);      // la red ve el estado real
    sincronizada = true;
    Serial.printf("En la red; luz %s, nivel %u\n",
                  estado ? "encendida" : "apagada", nivel);
  }
  static uint32_t pulsadoDesde = 0;
  static bool antes = HIGH;
  const bool ahora = digitalRead(PIN_BOTON);
  if (antes == HIGH && ahora == LOW) pulsadoDesde = millis();
  if (ahora == LOW && millis() - pulsadoDesde > FABRICA_MS) {
    Serial.println("Reinicio de fábrica de Zigbee");
    Zigbee.factoryReset();
  }
  if (antes == LOW && ahora == HIGH && millis() - pulsadoDesde > 30) {
    if (Zigbee.connected()) luz.setLightState(!estado);  // e informa
    else alCambiar(!estado, nivel);   // sin red, solo la salida
  }
  antes = ahora;
  salida::atender();
  delay(10);
}
