// Capítulo 25 — Motor de continua con puente H (DRV8833 o TB6612) y
// MCPWM a 20 kHz. Órdenes por el monitor serie:
//   número de -100 a 100  ciclo objetivo en % (el signo es el sentido)
//   f   freno (IN1 = IN2 = 1)      l   rueda libre (IN1 = IN2 = 0)
//   d   decaimiento lento          D   decaimiento rápido
//   a N rampa de N % por segundo (0 = sin rampa)
// El ciclo no salta al objetivo: sube o baja en rampa, cada 1 ms.
#include <Arduino.h>
#include "puente_h.h"

#if CONFIG_IDF_TARGET_ESP32
constexpr int PIN_IN1 = 18;  // AIN1 del DRV8833 (o AIN1 del TB6612)
constexpr int PIN_IN2 = 19;  // AIN2
#elif CONFIG_IDF_TARGET_ESP32H2
constexpr int PIN_IN1 = 10;
constexpr int PIN_IN2 = 11;
#elif CONFIG_IDF_TARGET_ESP32C6
constexpr int PIN_IN1 = 18;
constexpr int PIN_IN2 = 19;
#else  // ESP32-S3
constexpr int PIN_IN1 = 4;
constexpr int PIN_IN2 = 5;
#endif

constexpr uint32_t FREC_PWM_HZ = 20000;  // por encima del oído
constexpr uint32_t PASO_RAMPA_US = 1000; // la rampa avanza cada 1 ms

PuenteH puente;
float objetivo = 0;        // ciclo pedido, de -1 a 1
float actual = 0;          // ciclo aplicado
float rampaPorSegundo = 1.0f;  // 100 % por segundo
bool parado = true;        // freno o rueda libre en curso
uint32_t ultimoPaso = 0, ultimoInforme = 0;

void leerOrden() {
  String s = Serial.readStringUntil('\n');
  s.trim();
  if (s.isEmpty()) return;
  const char c = s.charAt(0);
  if (c == 'f') {
    puente.frenar(); parado = true; objetivo = actual = 0;
  } else if (c == 'l') {
    puente.ruedaLibre(); parado = true; objetivo = actual = 0;
  } else if (c == 'd') {
    puente.decaimiento(PuenteH::Decaimiento::Lento);
  } else if (c == 'D') {
    puente.decaimiento(PuenteH::Decaimiento::Rapido);
  } else if (c == 'a') {
    rampaPorSegundo = s.substring(1).toFloat() / 100.0f;
  } else {
    objetivo = constrain(s.toFloat(), -100.0f, 100.0f) / 100.0f;
    parado = false;
  }
  Serial.printf("> %s\n", s.c_str());
}

// Acerca el ciclo aplicado al objetivo sin pasar de la pendiente.
void avanzarRampa() {
  if (parado) return;
  const float paso = rampaPorSegundo * PASO_RAMPA_US * 1e-6f;
  if (rampaPorSegundo <= 0 || fabsf(objetivo - actual) <= paso) {
    actual = objetivo;
  } else {
    actual += (objetivo > actual) ? paso : -paso;
  }
  puente.fijar(actual);
}

void setup() {
  Serial.begin(115200);
  Serial.setTimeout(20);
  delay(1500);
  puente.iniciar(PIN_IN1, PIN_IN2, FREC_PWM_HZ);
  Serial.printf("PWM %lu Hz, %lu ticks por periodo\n",
                (unsigned long)FREC_PWM_HZ,
                (unsigned long)puente.periodoTicks());
  Serial.println("Ordenes: -100..100, f, l, d, D, a N");
}

void loop() {
  if (Serial.available()) leerOrden();
  const uint32_t ahora = micros();
  if (ahora - ultimoPaso >= PASO_RAMPA_US) {
    ultimoPaso += PASO_RAMPA_US;
    avanzarRampa();
  }
  if (millis() - ultimoInforme >= 200) {
    ultimoInforme = millis();
    Serial.printf("objetivo %6.1f %%  aplicado %6.1f %%%s\n",
                  objetivo * 100, actual * 100,
                  parado ? "  (parado)" : "");
  }
}
