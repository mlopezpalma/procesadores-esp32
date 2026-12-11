// Capítulo 47 — Interruptor Zigbee enlazado a la bombilla, sin
// centralita. Esta placa crea la red (coordinador). Cuando una luz se
// une, pregunta qué endpoints tienen el cluster On/Off (Match_Desc) y
// crea un enlace (Bind) en su propia tabla. Desde entonces, el botón
// manda Toggle directamente a la luz.
#include <Arduino.h>
#ifndef ZIGBEE_MODE_ZCZR
#error "Compila con -DZIGBEE_MODE_ZCZR y la partición zigbee_zczr.csv"
#endif
#include "Zigbee.h"

constexpr uint8_t PIN_BOTON = 9;  // BOOT de la placa
constexpr uint8_t ENDPOINT = 5;
// segundos que la red admite nodos nuevos tras arrancar
constexpr uint8_t RED_ABIERTA_S = 180;
// canal 25: libre de los WiFi 1, 6 y 11 (cálculo del capítulo)
constexpr uint32_t CANALES = 1UL << 25;

ZigbeeSwitch interruptor(ENDPOINT);

// respuesta a la lectura del atributo OnOff de la luz
void alSaberEstado(bool encendida) {
  Serial.printf("La luz dice que está %s\n",
                encendida ? "encendida" : "apagada");
}

void setup() {
  Serial.begin(115200);
  pinMode(PIN_BOTON, INPUT_PULLUP);
  interruptor.setManufacturerAndModel("LibroESP32",
                                      "LibroInterruptor47c");
  // enlaza todas las luces que se unan, no solo la primera
  interruptor.allowMultipleBinding(true);
  interruptor.onLightStateChange(alSaberEstado);
  Zigbee.addEndpoint(&interruptor);
  Zigbee.setPrimaryChannelMask(CANALES);
  Zigbee.setRebootOpenNetwork(RED_ABIERTA_S);
  if (!Zigbee.begin(ZIGBEE_COORDINATOR)) {
    Serial.println("Zigbee no arranca; reinicio");
    ESP.restart();
  }
  Serial.printf("Red creada en el canal %u, PAN 0x%04x; abierta %u s\n",
                esp_zb_get_current_channel(), esp_zb_get_pan_id(),
                RED_ABIERTA_S);
}

void loop() {
  static uint32_t ultimaLista = 0;
  static uint32_t pulsadoDesde = 0;
  static bool antes = HIGH;
  bool ahora = digitalRead(PIN_BOTON);
  if (antes == HIGH && ahora == LOW) pulsadoDesde = millis();
  if (antes == LOW && ahora == HIGH && millis() - pulsadoDesde > 30) {
    if (!interruptor.bound()) {
      Serial.println("Aún no hay ninguna luz enlazada");
    } else if (millis() - pulsadoDesde > 2000) {
      // pulsación larga: lee el estado de las luces
      interruptor.getLightState();
    } else {
      // a todos los destinos de la tabla de enlaces
      interruptor.lightToggle();
      Serial.println("Toggle enviado");
    }
  }
  antes = ahora;
  // cada 10 s, la tabla de enlaces
  if (millis() - ultimaLista > 10000) {
    ultimaLista = millis();
    interruptor.printBoundDevices(Serial);
  }
  delay(10);
}
