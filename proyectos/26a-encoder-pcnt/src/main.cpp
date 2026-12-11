// Capítulo 26 — Encoder en cuadratura con el PCNT y dos formas de medir
// la velocidad: por diferencia de cuentas en una ventana fija y por el
// periodo entre flancos de subida de A. Mueve el motor con el puente H
// del capítulo 25: escribe un ciclo de -100 a 100 en el monitor serie.
#include <Arduino.h>
#include <esp_timer.h>
#include "encoder.h"
#include "puente_h.h"

#if CONFIG_IDF_TARGET_ESP32
constexpr int PIN_IN1 = 18, PIN_IN2 = 19;  // puente H
constexpr int PIN_A = 32, PIN_B = 33;      // encoder (con pull-up)
#elif CONFIG_IDF_TARGET_ESP32H2
constexpr int PIN_IN1 = 10, PIN_IN2 = 11;
constexpr int PIN_A = 1, PIN_B = 0;
#elif CONFIG_IDF_TARGET_ESP32C6
constexpr int PIN_IN1 = 18, PIN_IN2 = 19;
constexpr int PIN_A = 6, PIN_B = 7;
#else  // ESP32-S3
constexpr int PIN_IN1 = 4, PIN_IN2 = 5;
constexpr int PIN_A = 6, PIN_B = 7;
#endif

// Encoder del motorreductor de ejemplo (hipótesis del libro).
constexpr int PULSOS_MOTOR = 11;   // pulsos de A por vuelta del motor
constexpr int REDUCTORA = 30;      // vueltas del motor por vuelta
constexpr int CUENTAS_VUELTA = PULSOS_MOTOR * 4 * REDUCTORA;  // 1320
constexpr int FLANCOS_A_VUELTA = PULSOS_MOTOR * REDUCTORA;   // 330
constexpr uint32_t VENTANA_US = 10000;   // diferencia cada 10 ms
constexpr int64_t SIN_FLANCOS_US = 100000;  // > 100 ms: parado

EncoderPcnt encoder;
PuenteH puente;
volatile int64_t ultimoFlanco = 0;  // instante del último flanco de A
volatile int64_t periodoA = 0;      // tiempo entre los dos últimos

// Interrupción en cada subida de A: anota el instante y el periodo.
void ARDUINO_ISR_ATTR flancoA() {
  const int64_t ahora = esp_timer_get_time();
  periodoA = ahora - ultimoFlanco;
  ultimoFlanco = ahora;
}

void setup() {
  Serial.begin(115200);
  Serial.setTimeout(20);
  delay(1500);
  encoder.iniciar(PIN_A, PIN_B, 1000);
  attachInterrupt(PIN_A, flancoA, RISING);
  puente.iniciar(PIN_IN1, PIN_IN2, 20000);
  Serial.printf("%d cuentas por vuelta de salida\n", CUENTAS_VUELTA);
  Serial.println("cuentas  vueltas  w_dif(rad/s)  w_per(rad/s)");
}

void loop() {
  static uint32_t ultimaVentana = micros();
  static int cuentasPrevias = 0;
  static float wDif = 0;
  static uint32_t ultimoInforme = 0;

  if (Serial.available()) {  // ciclo del motor en %
    const float c = Serial.readStringUntil('\n').toFloat();
    puente.fijar(constrain(c, -100.0f, 100.0f) / 100.0f);
  }

  // Velocidad por diferencia: cuentas en la ventana / tiempo.
  if (micros() - ultimaVentana >= VENTANA_US) {
    ultimaVentana += VENTANA_US;
    const int c = encoder.cuentas();
    wDif = (c - cuentasPrevias) * TWO_PI /
           (CUENTAS_VUELTA * VENTANA_US * 1e-6f);
    cuentasPrevias = c;
  }

  if (millis() - ultimoInforme >= 100) {
    ultimoInforme = millis();
    noInterrupts();  // copia coherente de las dos variables
    const int64_t per = periodoA, ult = ultimoFlanco;
    interrupts();
    // Velocidad por periodo: un flanco de A = 1/330 de vuelta.
    float wPer = 0;
    if (per > 0 && esp_timer_get_time() - ult < SIN_FLANCOS_US) {
      wPer = TWO_PI / (FLANCOS_A_VUELTA * per * 1e-6f);
      if (wDif < 0) wPer = -wPer;  // el periodo no da el sentido
    }
    const int c = encoder.cuentas();
    Serial.printf("%7d  %7.3f  %12.3f  %12.3f\n", c,
                  float(c) / CUENTAS_VUELTA, wDif, wPer);
  }
}
