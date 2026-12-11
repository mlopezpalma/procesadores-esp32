// 50e — Sensor de contacto (puerta) y de ocupación (PIR) en Matter.
// Endpoint 1: Contact Sensor (cluster Boolean State): StateValue =
// true con la puerta cerrada (imán junto al reed). Endpoint 2:
// Occupancy Sensor (cluster Occupancy Sensing, tipo PIR).
// El reed va a GND con pull-up interno; el PIR HC-SR501 da 3,3 V en
// su salida mientras detecta (alimentado a 5 V).
#include <Arduino.h>
#include <Matter.h>
#include "matter_comun.h"

#if CONFIG_IDF_TARGET_ESP32S3 || CONFIG_IDF_TARGET_ESP32C3
constexpr uint8_t PIN_REED = 4, PIN_PIR = 5;
#elif CONFIG_IDF_TARGET_ESP32C6
constexpr uint8_t PIN_REED = 18, PIN_PIR = 19;
#else
constexpr uint8_t PIN_REED = 10, PIN_PIR = 11;   // ESP32-H2
#endif
constexpr uint32_t REBOTE_MS = 50;

MatterContactSensor contacto;
MatterOccupancySensor presencia;
bool cerradaPublicada, ocupadoPublicado;
bool lecturaReed;
uint32_t cambioReed = 0;

void setup() {
  Serial.begin(115200);
  pinMode(PIN_REED, INPUT_PULLUP);    // cerrado = LOW
  pinMode(PIN_PIR, INPUT);
  elegirRed();
  contacto.begin();
  presencia.begin(false, MatterOccupancySensor::
                             OCCUPANCY_SENSOR_TYPE_PIR);
  identidad("Puerta 50e");
  Matter.begin();
  mostrarCodigos();
  matterWaitUntilReady();
  // Boolean State solo admite el valor real después de begin()
  lecturaReed = digitalRead(PIN_REED) == LOW;
  cerradaPublicada = lecturaReed;
  contacto.setContact(cerradaPublicada);
  ocupadoPublicado = digitalRead(PIN_PIR) == HIGH;
  presencia.setOccupancy(ocupadoPublicado);
}

void loop() {
  matterRestartIfNoFabric();
  bool r = digitalRead(PIN_REED) == LOW;
  if (r != lecturaReed) {             // antirrebote del reed
    lecturaReed = r;
    cambioReed = millis();
  }
  if (millis() - cambioReed > REBOTE_MS && r != cerradaPublicada) {
    cerradaPublicada = r;
    contacto.setContact(r);
    Serial.printf("Puerta %s\n", r ? "cerrada" : "abierta");
  }
  bool p = digitalRead(PIN_PIR) == HIGH;   // el PIR ya filtra
  if (p != ocupadoPublicado) {
    ocupadoPublicado = p;
    presencia.setOccupancy(p);
    Serial.printf("Ocupación %d\n", p);
  }
  delay(10);
}
