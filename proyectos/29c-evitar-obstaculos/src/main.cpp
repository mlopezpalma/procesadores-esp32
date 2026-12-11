// Capítulo 29, proyecto 29c — Evitar obstáculos con dos sensores.
// El láser VL53L0X mide una mancha estrecha cada 33 ms; el HC-SR04
// ve un cono ancho cada 60 ms (y ve cristales, que el láser
// atraviesa). Se usa la menor de las dos distancias válidas.
// Comportamiento (máquina de estados):
//   AVANZA: v baja en línea recta de vMax (a D_LENTO) a 0 (a D_PARA)
//   GIRA:   gira en el sitio hasta ver libre más allá de D_LIBRE,
//           alternando el sentido para no quedarse en un rincón.
#include <Arduino.h>
#include <VL53L0X.h>
#include <Wire.h>
#include <esp_timer.h>
#include "motores_ledc.h"

#if CONFIG_IDF_TARGET_ESP32
constexpr int M_I1 = 18, M_I2 = 19, M_D1 = 25, M_D2 = 26;
constexpr int SDA_ = 21, SCL_ = 22, TRIG = 27, ECO = 35;
#elif CONFIG_IDF_TARGET_ESP32S2 || CONFIG_IDF_TARGET_ESP32S3
constexpr int M_I1 = 15, M_I2 = 16, M_D1 = 17, M_D2 = 18;
constexpr int SDA_ = 8, SCL_ = 9, TRIG = 4, ECO = 5;
#elif CONFIG_IDF_TARGET_ESP32C3
constexpr int M_I1 = 5, M_I2 = 6, M_D1 = 7, M_D2 = 10;
constexpr int SDA_ = 0, SCL_ = 1, TRIG = 3, ECO = 4;
#elif CONFIG_IDF_TARGET_ESP32C6
constexpr int M_I1 = 18, M_I2 = 19, M_D1 = 20, M_D2 = 21;
constexpr int SDA_ = 6, SCL_ = 7, TRIG = 2, ECO = 3;
#else  // ESP32-H2
constexpr int M_I1 = 10, M_I2 = 11, M_D1 = 12, M_D2 = 13;
constexpr int SDA_ = 2, SCL_ = 3, TRIG = 4, ECO = 5;
#endif

constexpr float D_PARA = 0.15f;   // m: por debajo, se para y gira
constexpr float D_LENTO = 0.60f;  // m: por encima, a toda velocidad
constexpr float D_LIBRE = 0.40f;  // m: deja de girar
constexpr float V_MAX = 0.30f;    // m/s
constexpr float W_GIRO = 2.0f;    // rad/s al girar
constexpr float RADIO = 0.0325f, VIA = 0.150f, W_RUEDA_MAX = 19.9f;
constexpr float C_SONIDO = 343.2f;  // m/s a 20 °C (como en 22a)

VL53L0X tof;
MotorLedc motorI, motorD;
volatile int64_t tSubida = 0, tBajada = 0;
volatile bool eco = false;
bool hayTof = false;

static void IRAM_ATTR alEco() {   // cronometra el pulso ECHO
  const int64_t t = esp_timer_get_time();
  if (digitalRead(ECO)) tSubida = t;
  else { tBajada = t; eco = true; }
}

void mover(float v, float w) {  // igual que en 29b
  const float wi = (v - w * VIA / 2) / RADIO;
  const float wd = (v + w * VIA / 2) / RADIO;
  const float mayor = max(fabsf(wi), fabsf(wd));
  const float f = mayor > W_RUEDA_MAX ? W_RUEDA_MAX / mayor : 1;
  motorI.fijar(wi * f / W_RUEDA_MAX);
  motorD.fijar(wd * f / W_RUEDA_MAX);
}

void setup() {
  Serial.begin(115200);
  motorI.iniciar(M_I1, M_I2);
  motorD.iniciar(M_D1, M_D2);
  pinMode(TRIG, OUTPUT);
  pinMode(ECO, INPUT);
  attachInterrupt(ECO, alEco, CHANGE);
  Wire.begin(SDA_, SCL_, 400000);
  tof.setTimeout(100);
  hayTof = tof.init();
  if (hayTof) {
    tof.setMeasurementTimingBudget(33000);  // µs por medida
    tof.startContinuous();
  }
  Serial.printf("# VL53L0X %s\n", hayTof ? "listo" : "no responde");
}

void loop() {
  static uint32_t tDisparo = 0;
  static float dUs = 9, dTof = 9;   // m; 9 = «nada a la vista»
  static enum { AVANZA, GIRA } estado = AVANZA;
  static float sentido = 1;
  // Ultrasonidos: un disparo cada 60 ms; el eco llega solo
  if (millis() - tDisparo >= 60) {
    if (eco) {
      const float vuelo = (tBajada - tSubida) * 1e-6f;
      dUs = vuelo > 0 && vuelo < 0.025f ? vuelo * C_SONIDO / 2 : 9;
    }
    tDisparo = millis();
    eco = false;
    digitalWrite(TRIG, HIGH);
    delayMicroseconds(10);
    digitalWrite(TRIG, LOW);
  }
  // Láser: lee solo si hay una medida nueva (bit de dato listo)
  if (hayTof && (tof.readReg(VL53L0X::RESULT_INTERRUPT_STATUS) & 7)) {
    const uint16_t mm = tof.readRangeContinuousMillimeters();
    dTof = (mm > 30 && mm < 2000) ? mm * 1e-3f : 9;
  }
  const float d = min(dUs, dTof);
  if (estado == AVANZA) {
    const float f = constrain((d - D_PARA) / (D_LENTO - D_PARA), 0, 1);
    mover(V_MAX * f, 0);
    if (d < D_PARA) { estado = GIRA; sentido = -sentido; }
  } else {
    mover(0, sentido * W_GIRO);
    if (d > D_LIBRE) estado = AVANZA;
  }
  static uint32_t tInfo = 0;
  if (millis() - tInfo >= 200) {
    tInfo = millis();
    Serial.printf("us %.2f  tof %.2f  d %.2f  %s\n", dUs, dTof, d,
                  estado == AVANZA ? "avanza" : "gira");
  }
}
