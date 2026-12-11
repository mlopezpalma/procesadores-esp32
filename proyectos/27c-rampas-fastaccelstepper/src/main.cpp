// Capítulo 27c — Rampas trapezoidal y en S con FastAccelStepper.
// Los pulsos STEP los genera un periférico (MCPWM+PCNT o RMT, según
// el chip), no la CPU: la rampa no tiembla aunque el programa esté
// ocupado. Cada movimiento se registra cada 5 ms como CSV
// (t_ms,posicion,velocidad_mHz) para dibujarlo en el PC.
// Órdenes: t (trapezoidal), s 400 (en S: la aceleración crece en
//          línea durante 400 micropasos), j 2000 (arranque a saltos)
#include <Arduino.h>
#include <FastAccelStepper.h>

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

constexpr int32_t DISTANCIA = 3200;     // una vuelta a 1/16
constexpr uint32_t V_MAX = 3200;        // micropasos/s
constexpr int32_t ACEL = 6400;          // micropasos/s²

FastAccelStepperEngine motor;
FastAccelStepper *eje = nullptr;

// Mueve DISTANCIA en un sentido u otro y registra la rampa.
void moverYRegistrar(uint32_t lineal, uint32_t salto) {
  static int32_t sentido = 1;
  eje->setSpeedInHz(V_MAX);
  eje->setAcceleration(ACEL);
  eje->setLinearAcceleration(lineal);  // 0 = trapezoidal
  eje->setJumpStart(salto);            // 0 = desde parado
  const uint32_t t0 = millis();
  eje->move(sentido * DISTANCIA);
  sentido = -sentido;
  Serial.println("t_ms,posicion,velocidad_mHz");
  do {
    Serial.printf("%lu,%ld,%ld\n", (unsigned long)(millis() - t0),
                  (long)eje->getCurrentPosition(),
                  (long)eje->getCurrentSpeedInMilliHz());
    delay(5);
  } while (eje->isRunning());
  Serial.printf("fin: %lu ms\n", (unsigned long)(millis() - t0));
}

void setup() {
  Serial.begin(115200);
  Serial.setTimeout(20);
  delay(1500);
  motor.init();
  eje = motor.stepperConnectToPin(PIN_STEP);
  if (!eje) { Serial.println("sin generador de pasos"); return; }
  eje->setDirectionPin(PIN_DIR);
  eje->setEnablePin(PIN_EN);
  eje->setAutoEnable(true);
  Serial.println("27c: t, s N o j N");
}

void loop() {
  if (!eje || !Serial.available()) return;
  String l = Serial.readStringUntil('\n');
  l.trim();
  const long n = l.length() > 2 ? l.substring(2).toInt() : 0;
  if (l.startsWith("t")) moverYRegistrar(0, 0);
  else if (l.startsWith("s")) moverYRegistrar(n, 0);
  else if (l.startsWith("j")) moverYRegistrar(0, n);
}
