// imu.h — MPU6050 (GY-521) para los proyectos de gestos del cap. 69.
// Pines del capítulo 21 (proyecto 21a). Escalas: ±4 g, porque una
// sacudida con la gravedad pasa de 2 g, y ±500 °/s; filtro interno
// de 21 Hz, por debajo de la mitad de los 50 Hz de muestreo.
#pragma once
#include <Arduino.h>
#include <Wire.h>
#include <Adafruit_MPU6050.h>

#if CONFIG_IDF_TARGET_ESP32
constexpr int PIN_SDA = 21, PIN_SCL = 22;
#elif CONFIG_IDF_TARGET_ESP32S2 || CONFIG_IDF_TARGET_ESP32S3
constexpr int PIN_SDA = 8, PIN_SCL = 9;
#elif CONFIG_IDF_TARGET_ESP32H2
constexpr int PIN_SDA = 12, PIN_SCL = 22;
#else  // C3 y C6: el 8 y el 9 son pines de arranque
constexpr int PIN_SDA = 6, PIN_SCL = 7;
#endif
constexpr float FS_IMU = 50.0f;         // Hz, como en el entrenamiento
constexpr uint32_t PERIODO_US = 20000;  // 1 / 50 Hz
constexpr int MUESTRAS = 64;            // ventana de 1,28 s
constexpr float G0 = 9.80665f;          // la biblioteca da m/s²

static Adafruit_MPU6050 mpu;

inline bool iniciarIMU() {
  Wire.begin(PIN_SDA, PIN_SCL, 400000);
  if (!mpu.begin()) return false;
  mpu.setAccelerometerRange(MPU6050_RANGE_4_G);
  mpu.setGyroRange(MPU6050_RANGE_500_DEG);
  mpu.setFilterBandwidth(MPU6050_BAND_21_HZ);
  return true;
}

// v = {ax, ay, az en g; gx, gy, gz en °/s}
inline void leerIMU(float v[6]) {
  sensors_event_t a, g, t;
  mpu.getEvent(&a, &g, &t);
  v[0] = a.acceleration.x / G0;
  v[1] = a.acceleration.y / G0;
  v[2] = a.acceleration.z / G0;
  v[3] = g.gyro.x * RAD_TO_DEG;  // la biblioteca da rad/s
  v[4] = g.gyro.y * RAD_TO_DEG;
  v[5] = g.gyro.z * RAD_TO_DEG;
}
