// Capítulo 56b — Mando de juegos (gamepad) USB HID (S2 y S3).
// El joystick es la palanca izquierda; su pulsador, el botón THUMBL;
// B1, el botón A (SOUTH); BOOT, START. Solo se envía un informe
// cuando algo cambia: el host recuerda el último estado.
// Montaje: el mismo de 56a.
#include <Arduino.h>
#include "USB.h"
#include "USBHIDGamepad.h"

constexpr int PIN_JOY_X = 1;     // ADC1: eje X
constexpr int PIN_JOY_Y = 2;     // ADC1: eje Y
constexpr int PIN_JOY_SW = 4;    // pulsador del joystick, a GND
constexpr int PIN_B1 = 5;        // botón B1, a GND
constexpr int PIN_BOOT = 0;      // botón BOOT de la placa
constexpr int ZONA_MUERTA = 200; // cuentas de ADC alrededor del centro

USBHIDGamepad mando;
int centroX = 2048, centroY = 2048;

// Cuentas del ADC (0..4095) -> eje de −127 a 127 con zona muerta.
int8_t eje(int lectura, int centro) {
  int d = lectura - centro;
  if (abs(d) < ZONA_MUERTA) return 0;
  return constrain(d * 127 / 2048, -127, 127);
}

void setup() {
  Serial.begin(115200);
  pinMode(PIN_JOY_SW, INPUT_PULLUP);
  pinMode(PIN_B1, INPUT_PULLUP);
  pinMode(PIN_BOOT, INPUT_PULLUP);
  analogReadResolution(12);
  centroX = analogRead(PIN_JOY_X);
  centroY = analogRead(PIN_JOY_Y);
  mando.begin();
  USB.manufacturerName("Fabrica de Agentes");
  USB.productName("Mando 56b");
  USB.begin();
  Serial.println("56b: mando listo");
}

void loop() {
  static int8_t antX = 0, antY = 0;
  static uint32_t antBotones = 0, tLectura = 0;
  if (millis() - tLectura < 5) return;   // muestreo a 200 Hz
  tLectura = millis();
  int8_t x = eje(analogRead(PIN_JOY_X), centroX);
  int8_t y = eje(analogRead(PIN_JOY_Y), centroY);
  uint32_t botones = 0;                  // un bit por botón
  if (digitalRead(PIN_B1) == LOW) botones |= 1u << BUTTON_A;
  if (digitalRead(PIN_JOY_SW) == LOW) botones |= 1u << BUTTON_THUMBL;
  if (digitalRead(PIN_BOOT) == LOW) botones |= 1u << BUTTON_START;
  // pequeñas variaciones del ADC no merecen un informe
  bool cambio = abs(x - antX) > 2 || abs(y - antY) > 2 ||
                botones != antBotones;
  if (!cambio || !mando.send(x, y, 0, 0, 0, 0, HAT_CENTER, botones))
    return;
  antX = x;
  antY = y;
  antBotones = botones;
  Serial.printf("x=%4d y=%4d botones=0x%04lX\n", x, y,
                (unsigned long)botones);
}
