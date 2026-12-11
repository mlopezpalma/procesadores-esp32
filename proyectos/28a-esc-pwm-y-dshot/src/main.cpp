// Capítulo 28a — Un ESC mandado por PWM de 50 Hz o por DShot300.
// PWM: pulso de 1000 µs (parado) a 2000 µs (máximo) cada 20 ms, con
// ESP32Servo. DShot: tramas digitales de 16 bits que el RMT emite
// solo, con DShotRMT. Las dos salidas están en pines distintos;
// conecta el ESC a la que uses.
// Seguridad: arranca con el acelerador a 0 durante 3 s (armado), lo
// limita a LIMITE_PCT y lo vuelve a 0 si no llega una orden en 2 s.
// Órdenes: t 15 (15 %), 0 (parar)
#include <Arduino.h>
#include <DShotRMT.h>
#include <ESP32Servo.h>

#if CONFIG_IDF_TARGET_ESP32
constexpr int PIN_PWM = 25, PIN_DSHOT = 26;
#elif CONFIG_IDF_TARGET_ESP32S2 || CONFIG_IDF_TARGET_ESP32S3
constexpr int PIN_PWM = 4, PIN_DSHOT = 5;
#elif CONFIG_IDF_TARGET_ESP32C3
constexpr int PIN_PWM = 4, PIN_DSHOT = 5;
#elif CONFIG_IDF_TARGET_ESP32C6
constexpr int PIN_PWM = 18, PIN_DSHOT = 19;
#elif CONFIG_IDF_TARGET_ESP32H2
constexpr int PIN_PWM = 10, PIN_DSHOT = 11;
#endif

constexpr float LIMITE_PCT = 30;        // banco de pruebas, sin hélice
constexpr uint32_t ARMADO_MS = 3000, PLAZO_MS = 2000;
constexpr uint32_t PERIODO_DSHOT_US = 1000;   // 1 kHz de tramas

Servo esc;                              // salida PWM
DShotRMT dshot(PIN_DSHOT, DSHOT300, false);
float pct = 0;
uint32_t ultimaOrden = 0;

void setup() {
  Serial.begin(115200);
  Serial.setTimeout(20);
  delay(1500);
  esc.setPeriodHertz(50);
  esc.attach(PIN_PWM, 1000, 2000);
  esc.writeMicroseconds(1000);          // acelerador a 0
  const dshot_result_t r = dshot.begin();
  Serial.printf("DShot300 en GPIO%d: %s\n", PIN_DSHOT,
                r.success ? "listo" : "ERROR");
  ultimaOrden = millis();
}

void loop() {
  static uint32_t tTrama = 0;
  const bool armando = millis() < ARMADO_MS;
  if (!armando && millis() - ultimaOrden > PLAZO_MS && pct > 0) {
    pct = 0;                            // sin órdenes: se para
    Serial.println("plazo agotado: acelerador a 0");
  }
  const float p = armando ? 0 : pct;
  esc.writeMicroseconds(1000 + lround(10 * p));   // 1000…2000 us
  if (micros() - tTrama >= PERIODO_DSHOT_US) {
    tTrama = micros();
    if (p <= 0) dshot.sendThrottle(0);  // 0 = parar (orden 0)
    else dshot.sendThrottlePercent(p);  // 48…2047
  }
  if (!Serial.available()) return;
  String l = Serial.readStringUntil('\n');
  l.trim();
  ultimaOrden = millis();
  pct = l.startsWith("t") ? l.substring(2).toFloat() : 0;
  pct = constrain(pct, 0.0f, LIMITE_PCT);
  Serial.printf("acelerador %.1f %% -> PWM %ld us, DShot %u "
                "(trama 0x%04X)\n", pct, 1000 + lround(10 * pct),
                dshot.getThrottleValue(),
                dshot.getEncodedFrameValue());
}
