// Capítulo 56e — Controlador MIDI USB (clase Audio, subclase MIDI).
// Envía: joystick X -> control 1 (modulación), joystick Y -> pitch
// bend, pulsador del joystick -> nota 60 (do central), B1 -> nota 64,
// BOOT -> cambio de programa. Recibe: una nota enciende el LED con
// un brillo proporcional a la velocidad (LEDC, capítulo 5).
// Montaje: el de 56a más un LED con 330 Ω en GPIO6.
#include <Arduino.h>
#include "USB.h"
#include "USBMIDI.h"

constexpr int PIN_JOY_X = 1;
constexpr int PIN_JOY_Y = 2;
constexpr int PIN_JOY_SW = 4;
constexpr int PIN_B1 = 5;
constexpr int PIN_BOOT = 0;
constexpr int PIN_LED = 6;        // LED con 330 Ω a GND
constexpr uint8_t CANAL = 1;      // canales MIDI de 1 a 16

USBMIDI midi("Fabrica MIDI 56e");  // nombre que ve el programa

// Nota en el flanco: on al pulsar, off al soltar.
void tecla(int pin, uint8_t nota, bool &antes) {
  bool ahora = digitalRead(pin) == LOW;
  if (ahora && !antes) midi.noteOn(nota, 100, CANAL);
  if (!ahora && antes) midi.noteOff(nota, 0, CANAL);
  antes = ahora;
}

void setup() {
  Serial.begin(115200);
  for (int p : {PIN_JOY_SW, PIN_B1, PIN_BOOT}) {
    pinMode(p, INPUT_PULLUP);
  }
  ledcAttach(PIN_LED, 1000, 7);   // 7 bits: 0..127, como la velocidad
  analogReadResolution(12);
  midi.begin();
  USB.manufacturerName("Fabrica de Agentes");
  USB.productName("MIDI 56e");
  USB.begin();
  Serial.println("56e: MIDI listo");
}

void loop() {
  static bool antSW = false, antB1 = false, antBOOT = false;
  static uint8_t antCC = 255, programa = 0;
  static int antBend = 1 << 20;
  static uint32_t t = 0;
  tecla(PIN_JOY_SW, 60, antSW);
  tecla(PIN_B1, 64, antB1);
  bool boot = digitalRead(PIN_BOOT) == LOW;
  if (boot && !antBOOT) midi.programChange(++programa & 0x7F, CANAL);
  antBOOT = boot;
  if (millis() - t >= 10) {       // ejes a 100 Hz, solo si cambian
    t = millis();
    uint8_t cc = analogRead(PIN_JOY_X) >> 5;          // 0..127
    int bend = (analogRead(PIN_JOY_Y) << 2) - 8192;   // ±8192
    if (cc != antCC) midi.controlChange(1, cc, CANAL);
    if (abs(bend - antBend) > 64) midi.pitchBend((int16_t)bend, CANAL);
    antCC = cc;
    if (abs(bend - antBend) > 64) antBend = bend;
  }
  midiEventPacket_t p;            // lo que llega del PC
  while (midi.readPacket(&p)) {
    uint8_t tipo = p.byte1 & 0xF0;
    if (tipo == 0x90 && p.byte3 > 0) ledcWrite(PIN_LED, p.byte3);
    else if (tipo == 0x80 || tipo == 0x90) ledcWrite(PIN_LED, 0);
    Serial.printf("USB-MIDI %02X %02X %02X %02X\n", p.header,
                  p.byte1, p.byte2, p.byte3);
  }
}
