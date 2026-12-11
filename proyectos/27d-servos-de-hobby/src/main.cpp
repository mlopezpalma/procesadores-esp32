// Capítulo 27d — Dos servos de modelismo con ESP32Servo.
// La señal es un pulso cada 20 ms (50 Hz); su ancho, de 500 a
// 2400 µs en el SG90, es la posición que se pide. El programa no
// salta de golpe a la nueva posición: la alcanza con una velocidad
// máxima (grados/s), para no pedir al servo el pico de corriente
// de un arranque brusco ni dar golpes a la mecánica.
// Órdenes: 0 90  (servo 0 a 90°),  w 120  (velocidad en °/s)
#include <Arduino.h>
#include <ESP32Servo.h>

#if CONFIG_IDF_TARGET_ESP32
constexpr int PINES[2] = {25, 26};
#elif CONFIG_IDF_TARGET_ESP32S2 || CONFIG_IDF_TARGET_ESP32S3
constexpr int PINES[2] = {4, 5};
#elif CONFIG_IDF_TARGET_ESP32C3
constexpr int PINES[2] = {4, 5};
#elif CONFIG_IDF_TARGET_ESP32C6
constexpr int PINES[2] = {18, 19};
#elif CONFIG_IDF_TARGET_ESP32H2
constexpr int PINES[2] = {10, 11};
#endif

constexpr int ANCHO_MIN_US = 500;     // 0° (ajústalo a tu servo)
constexpr int ANCHO_MAX_US = 2400;    // 180°
constexpr uint32_t PERIODO_MS = 20;   // se actualiza cada pulso

Servo servo[2];
float actual[2] = {90, 90}, objetivo[2] = {90, 90};
float velocidad = 120;                // grados por segundo

int anchoDe(float grados) {
  grados = constrain(grados, 0.0f, 180.0f);
  return ANCHO_MIN_US +
         lround((ANCHO_MAX_US - ANCHO_MIN_US) * grados / 180.0f);
}

void setup() {
  Serial.begin(115200);
  Serial.setTimeout(20);
  delay(1500);
  for (int i = 0; i < 2; i++) {
    servo[i].setPeriodHertz(50);
    if (!servo[i].attach(PINES[i], ANCHO_MIN_US, ANCHO_MAX_US))
      Serial.printf("servo %d: no hay canal PWM\n", i);
    servo[i].writeMicroseconds(anchoDe(actual[i]));
  }
  Serial.println("27d: «n grados» o «w grados/s»");
}

void loop() {
  static uint32_t t = millis();
  if (millis() - t >= PERIODO_MS) {
    t += PERIODO_MS;
    const float paso = velocidad * PERIODO_MS / 1000.0f;
    for (int i = 0; i < 2; i++) {
      const float d = objetivo[i] - actual[i];
      actual[i] += constrain(d, -paso, paso);
      servo[i].writeMicroseconds(anchoDe(actual[i]));
    }
  }
  if (!Serial.available()) return;
  String l = Serial.readStringUntil('\n');
  l.trim();
  const float x = l.substring(2).toFloat();
  if (l[0] == 'w') velocidad = constrain(x, 1.0f, 600.0f);
  else if (l[0] == '0' || l[0] == '1') objetivo[l[0] - '0'] = x;
  Serial.printf("objetivo %.0f, %.0f  a %.0f grados/s -> %d us\n",
                objetivo[0], objetivo[1], velocidad,
                anchoDe(objetivo[0]));
}
