// Capítulo 28d — Encoder magnético AS5600 por I2C (robtillaart/AS5600).
// Antes de cerrar un lazo FOC hay que saber si el sensor mide bien:
// que ve el imán (ni muy débil ni muy fuerte), cuánto ruido tiene el
// ángulo en reposo y cuánto tarda una lectura por el bus.
// Imprime cada 200 ms: ángulo bruto (0…4095), grados, vueltas
// acumuladas, velocidad, estado del imán y ganancia automática (AGC).
#include <Arduino.h>
#include <AS5600.h>
#include <Wire.h>

#if CONFIG_IDF_TARGET_ESP32
constexpr int PIN_SDA = 21, PIN_SCL = 22;
#elif CONFIG_IDF_TARGET_ESP32S2 || CONFIG_IDF_TARGET_ESP32S3
constexpr int PIN_SDA = 8, PIN_SCL = 9;
#elif CONFIG_IDF_TARGET_ESP32C3 || CONFIG_IDF_TARGET_ESP32C6
constexpr int PIN_SDA = 6, PIN_SCL = 7;
#elif CONFIG_IDF_TARGET_ESP32H2
constexpr int PIN_SDA = 12, PIN_SCL = 22;
#endif

constexpr uint32_t F_I2C = 400000;
constexpr int N_RUIDO = 200;            // lecturas para el ruido

AS5600 encoder;                         // dirección 0x36

void medirRuidoYTiempo() {
  float suma = 0, suma2 = 0;
  const uint32_t t0 = micros();
  for (int i = 0; i < N_RUIDO; i++) {
    const float x = encoder.rawAngle();
    suma += x;
    suma2 += x * x;
  }
  const float dt = float(micros() - t0) / N_RUIDO;
  const float media = suma / N_RUIDO;
  const float sigma = sqrtf(max(0.0f, suma2 / N_RUIDO - media * media));
  Serial.printf("reposo: media %.1f, sigma %.2f cuentas (%.3f°), "
                "%.0f us por lectura\n", media, sigma,
                sigma * 360 / 4096, dt);
}

void setup() {
  Serial.begin(115200);
  delay(1500);
  Wire.begin(PIN_SDA, PIN_SCL, F_I2C);
  encoder.begin();                      // dirección por software
  Serial.printf("AS5600 %s\n", encoder.isConnected() ? "presente"
                                                     : "NO responde");
  medirRuidoYTiempo();                  // no muevas el eje ahora
  encoder.resetCumulativePosition(0);
}

void loop() {
  static uint32_t t = 0;
  if (millis() - t < 200) return;
  t = millis();
  const uint16_t bruto = encoder.rawAngle();
  const float grados = bruto * AS5600_RAW_TO_DEGREES;
  const int32_t acumulado = encoder.getCumulativePosition();
  const float vel = encoder.getAngularSpeed(AS5600_MODE_RPM);
  const char *iman = !encoder.detectMagnet()   ? "sin imán"
                     : encoder.magnetTooStrong() ? "muy fuerte"
                     : encoder.magnetTooWeak()   ? "muy débil"
                                                 : "bien";
  Serial.printf("%4u  %7.2f°  vueltas %ld  %7.1f rpm  imán %s  "
                "AGC %u\n", bruto, grados, (long)(acumulado / 4096),
                vel, iman, encoder.readAGC());
}
