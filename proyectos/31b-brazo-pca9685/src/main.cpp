// Capítulo 31, proyecto 31b — El brazo de 31a con un PCA9685: el
// chip genera los 16 PWM por su cuenta y el ESP32 solo le escribe,
// por I2C, dónde empieza y dónde acaba cada pulso (12 bits). La
// lógica (órdenes, inversa y trayectorias) es la de brazo_app.h.
#include <Adafruit_PWMServoDriver.h>
#include <Arduino.h>
#include <Wire.h>
#include "brazo_app.h"

#if CONFIG_IDF_TARGET_ESP32
constexpr int PIN_SDA = 21, PIN_SCL = 22;
#elif CONFIG_IDF_TARGET_ESP32S2 || CONFIG_IDF_TARGET_ESP32S3
constexpr int PIN_SDA = 8, PIN_SCL = 9;
#elif CONFIG_IDF_TARGET_ESP32H2
constexpr int PIN_SDA = 12, PIN_SCL = 22;
#else  // C3 y C6: el 8 y el 9 son pines de arranque
constexpr int PIN_SDA = 6, PIN_SCL = 7;
#endif
constexpr uint8_t CANALES[3] = {0, 1, 2};  // base, hombro, codo
constexpr float F_SERVO = 50;              // Hz
constexpr float F_OSC = 25e6;              // oscilador interno, Hz
constexpr uint32_t PERIODO_MS = 20;

Adafruit_PWMServoDriver pca(0x40, Wire);   // A0-A5 a GND

void escribirPca(const float us[3]) {
  // 4096 pasos por periodo de 20 ms: un paso son 4,88 µs
  for (int i = 0; i < 3; i++) {
    const uint16_t fin = lroundf(us[i] * 1e-6f * F_SERVO * 4096);
    pca.setPWM(CANALES[i], 0, fin);  // sube en 0, baja en «fin»
  }
}

void setup() {
  Serial.begin(115200);
  delay(1500);
  Wire.begin(PIN_SDA, PIN_SCL, 400000);
  if (!pca.begin()) Serial.println("# PCA9685 no responde");
  pca.setOscillatorFrequency(F_OSC);  // mídelo y corrígelo
  pca.setPWMFreq(F_SERVO);
  app::escribir = escribirPca;
  app::aplicar();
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
