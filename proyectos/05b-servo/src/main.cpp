// Capítulo 5 — Servo de modelismo con LEDC.
// Señal de 50 Hz (20 ms) con un pulso de ANCHO_MIN_US a ANCHO_MAX_US.
// Escribe un ángulo (0-180) en el monitor serie y pulsa Intro; si no
// escribes nada, el servo barre de 0 a 180 grados y vuelve.
#include <Arduino.h>

#if CONFIG_IDF_TARGET_ESP32
constexpr uint8_t PIN_SERVO = 18;  // cable de señal del servo
#elif CONFIG_IDF_TARGET_ESP32C6
constexpr uint8_t PIN_SERVO = 18;
#elif CONFIG_IDF_TARGET_ESP32H2
constexpr uint8_t PIN_SERVO = 10;
#else  // ESP32-S2, ESP32-S3 y ESP32-C3
constexpr uint8_t PIN_SERVO = 4;
#endif

constexpr uint32_t FREC_SERVO = 50;       // Hz: periodo de 20 ms
constexpr uint8_t BITS = 14;              // la usan todas las variantes
constexpr uint32_t PERIODO_US = 1000000 / FREC_SERVO;
constexpr uint32_t ANCHO_MIN_US = 1000;   // 0 grados (mira tu servo)
constexpr uint32_t ANCHO_MAX_US = 2000;   // 180 grados

// Convierte un ancho de pulso en microsegundos en cuentas de LEDC.
uint32_t cuentas(uint32_t anchoUs) {
  return (uint64_t)anchoUs * (1u << BITS) / PERIODO_US;
}

void moverA(int grados) {
  grados = constrain(grados, 0, 180);
  const uint32_t ancho =
      ANCHO_MIN_US + (ANCHO_MAX_US - ANCHO_MIN_US) * grados / 180;
  ledcWrite(PIN_SERVO, cuentas(ancho));
  Serial.printf("%3d grados -> %4lu us -> %5lu cuentas\n", grados,
                ancho, cuentas(ancho));
}

void setup() {
  Serial.begin(115200);
  delay(1500);
  if (!ledcAttach(PIN_SERVO, FREC_SERVO, BITS)) {
    Serial.println("ledcAttach ha fallado");
  }
  moverA(90);
}

void loop() {
  static int angulo = 0, paso = 10;
  static uint32_t ultimoPaso = 0;
  static bool manual = false;
  if (Serial.available()) {           // modo manual: manda el usuario
    manual = true;
    moverA(Serial.parseInt());
    while (Serial.available()) Serial.read();  // tira el fin de línea
  }
  if (!manual && millis() - ultimoPaso >= 300) {  // modo barrido
    ultimoPaso = millis();
    moverA(angulo);
    angulo += paso;
    if (angulo <= 0 || angulo >= 180) paso = -paso;
  }
}
