// Capítulo 48, ejercicio 8 — Ampliador de alcance que además gobierna
// un relé. Un enchufe Zigbee es router por ir conectado a la red
// eléctrica: el mismo nodo reenvía tráfico de la malla y obedece al
// cluster On/Off de su endpoint 1.
#include <Arduino.h>
#ifndef ZIGBEE_MODE_ZCZR
#error "Compila con -DZIGBEE_MODE_ZCZR y la partición zigbee_zczr.csv"
#endif
#include "Zigbee.h"

// entrada del módulo de relé (activo en alto)
constexpr uint8_t PIN_RELE = 22;
constexpr uint8_t PIN_BOTON = 9;  // BOOT: conmuta el relé a mano
constexpr uint8_t MAX_HIJOS = 20;

ZigbeePowerOutlet enchufe(1);

void alCambiar(bool encendido) {
  digitalWrite(PIN_RELE, encendido);
  Serial.printf("Relé %s\n", encendido ? "cerrado" : "abierto");
}

void setup() {
  Serial.begin(115200);
  pinMode(PIN_RELE, OUTPUT);
  pinMode(PIN_BOTON, INPUT_PULLUP);
  enchufe.setManufacturerAndModel("LibroESP32", "LibroAmpliadorRele");
  enchufe.onPowerOutletChange(alCambiar);
  Zigbee.addEndpoint(&enchufe);
  esp_zb_cfg_t cfg = ZIGBEE_DEFAULT_ROUTER_CONFIG();
  cfg.nwk_cfg.zczr_cfg.max_children = MAX_HIJOS;
  if (!Zigbee.begin(&cfg)) ESP.restart();
  while (!Zigbee.connected()) delay(100);
  Serial.printf("Router 0x%04x con relé, hasta %u hijos\n",
                esp_zb_get_short_address(), MAX_HIJOS);
}

void loop() {
  if (digitalRead(PIN_BOTON) == LOW) {
    enchufe.setState(!enchufe.getPowerOutletState());
    while (digitalRead(PIN_BOTON) == LOW) delay(10);
  }
  delay(20);
}
