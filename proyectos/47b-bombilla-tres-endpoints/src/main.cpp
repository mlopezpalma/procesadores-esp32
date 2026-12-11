// Capítulo 47 — Una «bombilla» Zigbee con tres endpoints: on/off,
// regulable y de color. Cada endpoint es una luz distinta para la red:
// el 10 enciende un LED, el 11 regula otro con PWM y el 12 mezcla un
// LED RGB de cátodo común.
#include <Arduino.h>
#ifndef ZIGBEE_MODE_ED
#error "Compila con -DZIGBEE_MODE_ED y la partición zigbee.csv"
#endif
#include "Zigbee.h"

constexpr uint8_t PIN_ONOFF = 22;  // LED blanco con 330 Ω (endpoint 10)
// LED blanco con 330 Ω, PWM (endpoint 11)
constexpr uint8_t PIN_REGULABLE = 0;
// LED RGB de cátodo común (endpoint 12)
constexpr uint8_t PIN_ROJO = 1;
constexpr uint8_t PIN_VERDE = 2;
constexpr uint8_t PIN_AZUL = 3;
// BOOT: pulsación corta conmuta la luz 10; 3 s, reinicio de fábrica
constexpr uint8_t PIN_BOTON = 9;
constexpr uint32_t PWM_HZ = 5000;
constexpr uint8_t PWM_BITS = 8;

ZigbeeLight luzOnOff(10);
ZigbeeDimmableLight luzRegulable(11);
ZigbeeColorDimmableLight luzColor(12);

// Callbacks: la pila llama aquí cuando otro nodo escribe en el cluster
// On/Off, Level o Color
void alCambiarOnOff(bool encendida) {
  digitalWrite(PIN_ONOFF, encendida);
}

void alCambiarRegulable(bool encendida, uint8_t nivel) {
  // nivel ZCL 0…254 → ciclo de trabajo
  ledcWrite(PIN_REGULABLE, encendida ? nivel : 0);
}

void alCambiarColor(bool encendida, uint8_t r, uint8_t g, uint8_t b,
                    uint8_t nivel) {
  // el nivel escala los tres canales
  float k = encendida ? nivel / 255.0f : 0;
  ledcWrite(PIN_ROJO, r * k);
  ledcWrite(PIN_VERDE, g * k);
  ledcWrite(PIN_AZUL, b * k);
}

void parpadear(uint16_t segundos) {  // Identify: la luz 10 parpadea
  digitalWrite(PIN_ONOFF, segundos ? (millis() / 250) % 2
                                   : luzOnOff.getLightState());
}

void setup() {
  Serial.begin(115200);
  pinMode(PIN_ONOFF, OUTPUT);
  pinMode(PIN_BOTON, INPUT_PULLUP);
  for (uint8_t p : {PIN_REGULABLE, PIN_ROJO, PIN_VERDE, PIN_AZUL})
    ledcAttach(p, PWM_HZ, PWM_BITS);

  luzOnOff.setManufacturerAndModel("LibroESP32", "LibroBombilla47b");
  luzOnOff.onLightChange(alCambiarOnOff);
  luzOnOff.onIdentify(parpadear);
  luzRegulable.onLightChange(alCambiarRegulable);
  luzColor.onLightChange(alCambiarColor);
  Zigbee.addEndpoint(&luzOnOff);
  Zigbee.addEndpoint(&luzRegulable);
  Zigbee.addEndpoint(&luzColor);

  // Una bombilla va enchufada: dispositivo final que escucha siempre
  // (rx_on_when_idle)
  Zigbee.setRxOnWhenIdle(true);
  if (!Zigbee.begin()) {
    Serial.println("Zigbee no arranca; reinicio");
    ESP.restart();
  }
  Serial.print("Buscando red");
  while (!Zigbee.connected()) {
    Serial.print('.');
    delay(100);
  }
  Serial.println(
      "\nEn la red: endpoints 10 (on/off), 11 (regulable) y 12 "
      "(color)");
}

void loop() {
  static uint32_t pulsadoDesde = 0;
  static bool antes = HIGH;
  bool ahora = digitalRead(PIN_BOTON);
  if (antes == HIGH && ahora == LOW) pulsadoDesde = millis();
  if (antes == LOW && ahora == HIGH && millis() - pulsadoDesde > 30) {
    if (millis() - pulsadoDesde > 3000) {
      Zigbee.factoryReset();  // olvida la red y reinicia
    } else {
      // cambia el estado e informa a la red
      luzOnOff.setLight(!luzOnOff.getLightState());
    }
  }
  antes = ahora;
  delay(10);
}
