// Capítulo 27a — Motor paso a paso con A4988 o DRV8825 y AccelStepper.
// Rampa trapezoidal generada por software: run() decide en cada
// llamada si toca dar un paso. El programa mide cada 0,5 s la
// velocidad real (pasos/s) y el mayor hueco entre dos llamadas a
// run(), que es lo que limita la velocidad máxima alcanzable.
// Órdenes por el monitor serie (terminadas en Intro):
//   m 3200   mueve 3200 micropasos (con signo)
//   v 4000   velocidad máxima en micropasos/s
//   a 8000   aceleración en micropasos/s²
//   e 0|1    desactiva o activa el controlador (pin EN)
#include <Arduino.h>
#include <AccelStepper.h>

#if CONFIG_IDF_TARGET_ESP32
constexpr int PIN_STEP = 25, PIN_DIR = 26, PIN_EN = 27;
#elif CONFIG_IDF_TARGET_ESP32S2 || CONFIG_IDF_TARGET_ESP32S3
constexpr int PIN_STEP = 4, PIN_DIR = 5, PIN_EN = 6;
#elif CONFIG_IDF_TARGET_ESP32C3
constexpr int PIN_STEP = 4, PIN_DIR = 5, PIN_EN = 10;
#elif CONFIG_IDF_TARGET_ESP32C6
constexpr int PIN_STEP = 18, PIN_DIR = 19, PIN_EN = 20;
#elif CONFIG_IDF_TARGET_ESP32H2
constexpr int PIN_STEP = 10, PIN_DIR = 11, PIN_EN = 12;
#endif

constexpr int MICROPASOS = 16;          // puentes MS1-MS3 del módulo
constexpr long PASOS_VUELTA = 200L * MICROPASOS;
constexpr unsigned ANCHO_PULSO_US = 2;  // A4988: 1 µs; DRV8825: 1,9

AccelStepper motor(AccelStepper::DRIVER, PIN_STEP, PIN_DIR);

uint32_t huecoMax = 0;                  // µs entre llamadas a run()

void ordenes() {
  if (!Serial.available()) return;
  String linea = Serial.readStringUntil('\n');
  linea.trim();
  if (linea.length() < 3) return;
  const float x = linea.substring(2).toFloat();
  switch (linea[0]) {
    case 'm': motor.move(long(x)); break;
    case 'v': motor.setMaxSpeed(x); break;
    case 'a': motor.setAcceleration(x); break;
    case 'e': digitalWrite(PIN_EN, x > 0 ? LOW : HIGH); break;
    default: Serial.println("orden: m, v, a o e"); return;
  }
  Serial.printf("ok %c %.0f\n", linea[0], x);
}

void setup() {
  Serial.begin(115200);
  Serial.setTimeout(20);                // no bloquear run()
  delay(1500);
  pinMode(PIN_EN, OUTPUT);
  digitalWrite(PIN_EN, LOW);            // EN activo a nivel bajo
  motor.setMinPulseWidth(ANCHO_PULSO_US);
  motor.setMaxSpeed(PASOS_VUELTA);      // 1 vuelta/s
  motor.setAcceleration(2.0 * PASOS_VUELTA);
  motor.move(PASOS_VUELTA);             // una vuelta al arrancar
  Serial.printf("27a: %ld micropasos/vuelta\n", PASOS_VUELTA);
}

void loop() {
  static uint32_t tAnterior = micros(), tInforme = millis();
  static long posInforme = 0;
  const uint32_t ahora = micros();
  huecoMax = max(huecoMax, ahora - tAnterior);
  tAnterior = ahora;

  motor.run();                          // como mucho, un paso

  if (millis() - tInforme >= 500) {     // informe cada 0,5 s
    const long pos = motor.currentPosition();
    const float v = (pos - posInforme) / 0.5f;
    Serial.printf("pos=%ld  v=%.0f pasos/s  hueco=%lu us\n", pos,
                  v, (unsigned long)huecoMax);
    posInforme = pos;
    tInforme = millis();
    huecoMax = 0;
    tAnterior = micros();               // no contar el printf
  }
  ordenes();
}
