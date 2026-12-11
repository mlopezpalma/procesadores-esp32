// Capítulo 46e — Mando de juegos BLE con ESP32-BLE-Gamepad 0.8.0
// (sobre NimBLE-Arduino 2.6.0). Un módulo de joystick analógico (dos
// potenciómetros y un pulsador) da los ejes X e Y y el botón 1; el
// botón BOOT es el botón 2. Windows, Linux, macOS y Android lo ven
// como un mando HID genérico.
#include <Arduino.h>
#include <BleGamepad.h>

#if CONFIG_IDF_TARGET_ESP32
constexpr int PIN_X = 34, PIN_Y = 35;  // ADC1: vale con radio activa
constexpr int PIN_PULSADOR = 32, PIN_BOOT = 0;
#elif CONFIG_IDF_TARGET_ESP32S3
constexpr int PIN_X = 1, PIN_Y = 2;
constexpr int PIN_PULSADOR = 10, PIN_BOOT = 0;
#elif CONFIG_IDF_TARGET_ESP32H2
constexpr int PIN_X = 4, PIN_Y = 5;
constexpr int PIN_PULSADOR = 10, PIN_BOOT = 9;
#else  // ESP32-C3 y ESP32-C6
constexpr int PIN_X = 0, PIN_Y = 1;
constexpr int PIN_PULSADOR = 3, PIN_BOOT = 9;
#endif

constexpr uint32_t PERIODO_MS = 10;  // 100 informes/s como máximo
constexpr int ZONA_MUERTA = 60;      // cuentas del ADC alrededor
                                     // del centro que se ignoran

BleGamepad mando("Fabrica-Mando", "Fabrica de Agentes", 100);
uint32_t ultimo = 0;
int centroX = 2048, centroY = 2048;  // se calibran al arrancar

// Lee un eje, quita la zona muerta y lo deja en 0..4095.
int16_t eje(int pin, int centro) {
  const int v = analogRead(pin);
  if (abs(v - centro) < ZONA_MUERTA) return 2048;
  return constrain(v - centro + 2048, 0, 4095);
}

void setup() {
  Serial.begin(115200);
  pinMode(PIN_PULSADOR, INPUT_PULLUP);
  pinMode(PIN_BOOT, INPUT_PULLUP);
  centroX = analogRead(PIN_X);  // el joystick suelto marca el centro
  centroY = analogRead(PIN_Y);

  BleGamepadConfiguration cfg;
  cfg.setAutoReport(false);  // un informe por ciclo, no por cambio
  cfg.setButtonCount(2);
  cfg.setHatSwitchCount(0);
  cfg.setWhichAxes(true, true, false, false, false, false, false,
                   false);  // solo X e Y
  cfg.setAxesMin(0);
  cfg.setAxesMax(4095);  // el mismo rango que el ADC de 12 bits
  mando.begin(&cfg);
  Serial.printf("Centro: X=%d Y=%d\n", centroX, centroY);
}

void loop() {
  if (millis() - ultimo < PERIODO_MS || !mando.isConnected()) return;
  ultimo = millis();
  mando.setX(eje(PIN_X, centroX));
  mando.setY(eje(PIN_Y, centroY));
  // Pulsador y BOOT van a masa al pulsar (LOW = pulsado).
  digitalRead(PIN_PULSADOR) ? mando.release(BUTTON_1)
                            : mando.press(BUTTON_1);
  digitalRead(PIN_BOOT) ? mando.release(BUTTON_2)
                        : mando.press(BUTTON_2);
  mando.sendReport();
}
