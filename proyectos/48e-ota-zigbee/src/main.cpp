// Capítulo 48 — Luz Zigbee que se actualiza por el aire con el cluster
// OTA (0x0019). Al unirse pide imagen nueva al servidor (el coordinador
// o Zigbee2MQTT); si el fabricante y el tipo coinciden y la versión es
// mayor, la descarga por bloques, la escribe en la otra partición de
// aplicación y reinicia con ella.
#include <Arduino.h>
#ifndef ZIGBEE_MODE_ED
#error "Compila con -DZIGBEE_MODE_ED y la partición zigbee.csv"
#endif
#include "Zigbee.h"

constexpr uint8_t PIN_LED = 8;  // LED RGB de la placa
// BOOT: conmuta la luz; 3 s, reinicio de fábrica
constexpr uint8_t PIN_BOTON = 9;
// Versiones OTA (las que escribe python/zigbee/ota.py): la de este
// binario y la que anunciará la imagen descargada
constexpr uint32_t VERSION_ACTUAL = 0x01010100;
constexpr uint32_t VERSION_DESCARGADA = 0x01010101;
constexpr uint16_t VERSION_HW = 0x0101;
// valores por defecto de addOTAClient
constexpr uint16_t FABRICANTE = 0x1001;
constexpr uint16_t TIPO_IMAGEN = 0x1011;

ZigbeeLight luz(1);
volatile bool actualizando = false;

void alCambiarLuz(bool encendida) {
  rgbLedWrite(PIN_LED, encendida ? 40 : 0, encendida ? 40 : 0,
              encendida ? 40 : 0);
}

void alCambiarOta(bool activa) {
  actualizando = activa;
  Serial.println(activa ? "OTA: descargando" : "OTA: terminada");
}

void setup() {
  Serial.begin(115200);
  pinMode(PIN_BOTON, INPUT_PULLUP);
  Serial.printf("Firmware 0x%08lX\n", VERSION_ACTUAL);
  luz.setManufacturerAndModel("LibroESP32", "LibroLuzOTA48e");
  luz.onLightChange(alCambiarLuz);
  luz.addOTAClient(VERSION_ACTUAL, VERSION_DESCARGADA, VERSION_HW,
                   FABRICANTE, TIPO_IMAGEN);
  luz.onOTAStateChange(alCambiarOta);
  Zigbee.setRxOnWhenIdle(true);
  Zigbee.addEndpoint(&luz);
  if (!Zigbee.begin()) ESP.restart();
  while (!Zigbee.connected()) delay(100);
  Serial.println("En la red; pido imagen nueva");
  luz.requestOTAUpdate();  // y después, cada hora, la propia pila
}

void loop() {
  static uint32_t pulsado = 0;
  if (digitalRead(PIN_BOTON) == LOW) {
    if (!pulsado) pulsado = millis();
  } else if (pulsado) {
    if (millis() - pulsado > 3000 && !actualizando)
      Zigbee.factoryReset();  // nunca en mitad de una OTA
    else if (millis() - pulsado > 30)
      luz.setLight(!luz.getLightState());
    pulsado = 0;
  }
  delay(10);
}
