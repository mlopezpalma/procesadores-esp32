// Capítulo 47 — Contacto de puerta, presencia (PIR) y vibración en un
// mismo dispositivo final. Contacto y vibración son zonas IAS (cluster
// 0x0500): antes de avisar deben «inscribirse» (enroll) en el
// coordinador. La presencia usa el cluster 0x0406.
#include <Arduino.h>
#ifndef ZIGBEE_MODE_ED
#error "Compila con -DZIGBEE_MODE_ED y la partición zigbee.csv"
#endif
#include <Preferences.h>
#include "Zigbee.h"

// reed a GND, pull-up interno: abierto = HIGH
constexpr uint8_t PIN_CONTACTO = 2;
// salida del HC-SR501 (3,3 V): presencia = HIGH
constexpr uint8_t PIN_PIR = 3;
// salida digital del SW-420: vibración = HIGH
constexpr uint8_t PIN_VIBRACION = 22;
constexpr uint8_t PIN_BOTON = 9;  // BOOT 3 s: reinicio de fábrica
constexpr uint32_t ANTIRREBOTE_MS = 50;
// la vibración se mantiene 2 s tras el último pulso
constexpr uint32_t VIBRACION_MS = 2000;

ZigbeeContactSwitch contacto(1);
ZigbeeOccupancySensor presencia(2);
ZigbeeVibrationSensor vibracion(3);
Preferences prefs;

// Entrada con antirrebote: devuelve true cuando cambia el estado
// estable
struct Entrada {
  uint8_t pin;
  bool estable, ultima;
  uint32_t desde;
  bool cambia() {
    bool v = digitalRead(pin);
    if (v != ultima) {
      ultima = v;
      desde = millis();
    }
    if (v != estable && millis() - desde > ANTIRREBOTE_MS) {
      estable = v;
      return true;
    }
    return false;
  }
};
Entrada eContacto{PIN_CONTACTO, LOW, LOW, 0},
    ePir{PIN_PIR, LOW, LOW, 0};

void inscribir(bool yaInscrito) {
  // Tras reiniciar basta con restaurar la inscripción guardada; la
  // primera vez se pide
  if (yaInscrito) {
    contacto.restoreIASZoneEnroll();
    vibracion.restoreIASZoneEnroll();
  } else {
    contacto.requestIASZoneEnroll();
    vibracion.requestIASZoneEnroll();
  }
  uint32_t t0 = millis();
  while ((!contacto.enrolled() || !vibracion.enrolled()) &&
         millis() - t0 < 10000)
    delay(50);
  Serial.printf("Zonas IAS: contacto %s, vibración %s\n",
                contacto.enrolled() ? "inscrita" : "NO",
                vibracion.enrolled() ? "inscrita" : "NO");
  if (!yaInscrito && contacto.enrolled() && vibracion.enrolled()) {
    prefs.begin("libro47d", false);
    prefs.putBool("inscrito", true);
    prefs.end();
  }
}

void setup() {
  Serial.begin(115200);
  pinMode(PIN_CONTACTO, INPUT_PULLUP);
  pinMode(PIN_PIR, INPUT);
  pinMode(PIN_VIBRACION, INPUT);
  pinMode(PIN_BOTON, INPUT_PULLUP);
  prefs.begin("libro47d", true);
  bool yaInscrito = prefs.getBool("inscrito", false);
  prefs.end();

  contacto.setManufacturerAndModel("LibroESP32", "LibroSensores47d");
  presencia.setSensorType(
      ESP_ZB_ZCL_OCCUPANCY_SENSING_OCCUPANCY_SENSOR_TYPE_PIR);
  Zigbee.addEndpoint(&contacto);
  Zigbee.addEndpoint(&presencia);
  Zigbee.addEndpoint(&vibracion);
  if (!Zigbee.begin()) ESP.restart();
  Serial.print("Buscando red");
  while (!Zigbee.connected()) {
    Serial.print('.');
    delay(100);
  }
  Serial.println();
  inscribir(yaInscrito);
}

void loop() {
  if (eContacto.cambia()) {
    // envían el cambio de zona
    eContacto.estable ? contacto.setOpen() : contacto.setClosed();
    Serial.printf("Puerta %s\n",
                  eContacto.estable ? "abierta" : "cerrada");
  }
  if (ePir.cambia()) {
    presencia.setOccupancy(ePir.estable);
    presencia.report();
    Serial.printf("Presencia %s\n", ePir.estable ? "sí" : "no");
  }
  // El SW-420 da pulsos mientras vibra: se alarga a VIBRACION_MS para
  // no inundar la red
  static uint32_t ultimoPulso = 0;
  static bool vibrando = false;
  if (digitalRead(PIN_VIBRACION)) ultimoPulso = millis();
  bool ahora = ultimoPulso && millis() - ultimoPulso < VIBRACION_MS;
  if (ahora != vibrando) {
    vibrando = ahora;
    vibracion.setVibration(vibrando);
    Serial.printf("Vibración %s\n", vibrando ? "sí" : "no");
  }
  // Reinicio de fábrica: BOOT pulsado 3 s
  static uint32_t pulsado = 0;
  if (digitalRead(PIN_BOTON) == LOW) {
    if (!pulsado) pulsado = millis();
    if (millis() - pulsado > 3000) {
      prefs.begin("libro47d", false);
      prefs.putBool("inscrito", false);
      prefs.end();
      Zigbee.factoryReset();
    }
  } else {
    pulsado = 0;
  }
  delay(5);
}
