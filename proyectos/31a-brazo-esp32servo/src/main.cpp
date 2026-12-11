// Capítulo 31, proyecto 31a — Brazo de 3 grados de libertad con tres
// servos movidos directamente por el ESP32 (biblioteca ESP32Servo,
// que usa el LEDC). Recibe órdenes por serie (brazo_app.h), calcula
// la cinemática inversa y mueve la punta por trayectorias suaves.
#include <Arduino.h>
#include <ESP32Servo.h>
#include "brazo_app.h"

#if CONFIG_IDF_TARGET_ESP32
constexpr int PINES[3] = {25, 26, 27};  // base, hombro, codo
#elif CONFIG_IDF_TARGET_ESP32C6
constexpr int PINES[3] = {18, 19, 20};
#elif CONFIG_IDF_TARGET_ESP32H2
constexpr int PINES[3] = {10, 11, 12};
#else  // S2, S3 y C3
constexpr int PINES[3] = {4, 5, 6};
#endif
constexpr uint32_t PERIODO_MS = 20;  // un pulso de servo: 50 Hz

Servo servo[3];

void escribirServos(const float us[3]) {
  for (int i = 0; i < 3; i++)
    servo[i].writeMicroseconds(lroundf(us[i]));
}

void setup() {
  Serial.begin(115200);
  delay(1500);
  for (int i = 0; i < 3; i++) {
    servo[i].setPeriodHertz(50);
    servo[i].setTimerWidth(14);  // 1,22 µs por paso (por defecto, 10)
    if (!servo[i].attach(PINES[i], 500, 2400))
      Serial.printf("# servo %d: no hay canal PWM\n", i);
  }
  app::escribir = escribirServos;
  app::aplicar();  // postura inicial: brazo en «L»
  Serial.println("# brazo listo");
}

void loop() {
  static uint32_t t = millis();
  static String linea;
  while (Serial.available()) {
    const char c = Serial.read();
    if (c == '\n') { app::orden(linea); linea = ""; } else linea += c;
  }
  if (millis() - t >= PERIODO_MS) {
    t += PERIODO_MS;
    app::paso();
  }
}
