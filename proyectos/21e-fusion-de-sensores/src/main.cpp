// Capítulo 21, proyecto 21e — Fusión de sensores: los mismos datos
// de un MPU6050 a 200 Hz pasan por el filtro complementario, el de
// Kalman y el de Madgwick (include/filtros_imu.h). Imprime una línea
// CSV cada 20 ms y, al arrancar, el coste de un paso de cada filtro.
#include <Arduino.h>
#include <Wire.h>
#include <esp_timer.h>
#include "filtros_imu.h"
#include "mpu6050_crudo.h"

#if CONFIG_IDF_TARGET_ESP32
constexpr int PIN_SDA = 21, PIN_SCL = 22;
#elif CONFIG_IDF_TARGET_ESP32S2 || CONFIG_IDF_TARGET_ESP32S3
constexpr int PIN_SDA = 8, PIN_SCL = 9;
#elif CONFIG_IDF_TARGET_ESP32H2
constexpr int PIN_SDA = 12, PIN_SCL = 22;
#else  // C3 y C6: el 8 y el 9 son pines de arranque
constexpr int PIN_SDA = 6, PIN_SCL = 7;
#endif
constexpr uint32_t PERIODO_US = 5000;  // 200 Hz
constexpr float DT = PERIODO_US * 1e-6f;
constexpr float TAU = 0.5f;            // complementario (s)
constexpr float BETA = 0.1f;           // Madgwick (rad/s)

imu::Complementario comp(DT, TAU);
imu::Kalman kal(DT);
imu::Madgwick mad(DT, BETA);
float sesgo[3] = {0, 0, 0};            // del giróscopo, en °/s

// Media del giróscopo con la placa quieta: es su sesgo.
static void calibrarGiro() {
  float a[3], g[3];
  double s[3] = {0, 0, 0};
  int n = 0;
  for (int i = 0; i < 400; i++, delay(5))
    if (mpu::leer(a, g)) {
      for (int k = 0; k < 3; k++) s[k] += g[k];
      n++;
    }
  for (int k = 0; k < 3 && n; k++) sesgo[k] = s[k] / n;
  Serial.printf("Sesgo del giro: %.3f %.3f %.3f °/s\n", sesgo[0],
                sesgo[1], sesgo[2]);
}

// Tiempo medio de un paso de cada filtro, con datos fijos.
static void medirCoste() {
  const real_t a[3] = {0.1f, 0.2f, 0.97f}, g[3] = {5, -3, 1};
  imu::Complementario c(DT, TAU);
  imu::Kalman k(DT);
  imu::Madgwick m(DT, BETA);
  const int N = 2000;
  int64_t t0 = esp_timer_get_time();
  for (int i = 0; i < N; i++) c.paso(a, g);
  int64_t t1 = esp_timer_get_time();
  for (int i = 0; i < N; i++) k.paso(a, g);
  int64_t t2 = esp_timer_get_time();
  for (int i = 0; i < N; i++) m.paso(a, g);
  int64_t t3 = esp_timer_get_time();
  Serial.printf("Coste por paso (µs): comp %.2f  kalman %.2f  "
                "madgwick %.2f\n", (t1 - t0) / float(N),
                (t2 - t1) / float(N), (t3 - t2) / float(N));
}

void setup() {
  Serial.begin(115200);
  delay(1000);
  Wire.begin(PIN_SDA, PIN_SCL, 400000);
  Wire.setTimeOut(20);
  medirCoste();
  // filtro paso bajo de 44 Hz y 1 kHz/(1 + 4) = 200 Hz de salida
  if (!mpu::iniciar(3, 4)) {
    Serial.println("MPU6050: no contesta en 0x68");
    return;
  }
  Serial.println("Quieta 2 s: calibrando el giróscopo...");
  calibrarGiro();
  Serial.println("t_ms,acel_a,acel_c,comp_a,comp_c,kal_a,kal_c,"
                 "mad_a,mad_c");
}

void loop() {
  static uint32_t proximo = micros();
  static uint32_t n = 0;
  if ((int32_t)(micros() - proximo) < 0) return;
  proximo += PERIODO_US;
  float a[3], g[3];
  if (!mpu::leer(a, g)) return;
  for (int k = 0; k < 3; k++) g[k] -= sesgo[k];
  imu::Angulos ac = imu::angulosAcel(a[0], a[1], a[2]);
  imu::Angulos ec = comp.paso(a, g);
  imu::Angulos ek = kal.paso(a, g);
  imu::Angulos em = mad.paso(a, g);
  if (++n % 4 == 0)  // 50 líneas por segundo
    Serial.printf("%lu,%.2f,%.2f,%.2f,%.2f,%.2f,%.2f,%.2f,%.2f\n",
                  (unsigned long)millis(), ac.alabeo, ac.cabeceo,
                  ec.alabeo, ec.cabeceo, ek.alabeo, ek.cabeceo,
                  em.alabeo, em.cabeceo);
}
