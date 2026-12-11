// Capítulo 21, proyecto 21a — Inclinación y calibración del
// acelerómetro en seis posiciones con un MPU6050 (biblioteca
// Adafruit MPU6050). Cada 200 ms imprime alabeo, cabeceo e
// inclinación respecto a la vertical. La orden «c» mide la media de
// 500 muestras en la posición pedida; tras las seis, calcula el
// offset y la escala de cada eje y escribe las seis medias en CSV
// para python/imu (ajuste completo por mínimos cuadrados).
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
constexpr float G0 = 9.80665f;  // la biblioteca da m/s²; 1 g estándar
constexpr int MUESTRAS = 500;   // por posición, a 200 Hz: 2,5 s
const char* const POS[6] = {"+X arriba", "-X arriba", "+Y arriba",
                            "-Y arriba", "+Z arriba", "-Z arriba"};

Adafruit_MPU6050 mpu;
float medias[6][3];
int posicion = 0;
float offset[3] = {0, 0, 0}, escala[3] = {1, 1, 1};

static void leerG(float a[3]) {
  sensors_event_t acel, giro, temp;
  mpu.getEvent(&acel, &giro, &temp);
  a[0] = acel.acceleration.x / G0;
  a[1] = acel.acceleration.y / G0;
  a[2] = acel.acceleration.z / G0;
}

static void calcular() {
  // eje k: posición 2k con el eje arriba (+1 g), 2k+1 abajo (−1 g)
  for (int k = 0; k < 3; k++) {
    float mas = medias[2 * k][k], menos = medias[2 * k + 1][k];
    offset[k] = (mas + menos) / 2;
    escala[k] = (mas - menos) / 2;
  }
  Serial.printf("Offset (mg): %.1f %.1f %.1f\n", offset[0] * 1000,
                offset[1] * 1000, offset[2] * 1000);
  Serial.printf("Escala:      %.4f %.4f %.4f\n", escala[0], escala[1],
                escala[2]);
  Serial.println("CSV (pos,ax,ay,az) para python -m imu calibrar:");
  for (int p = 0; p < 6; p++)
    Serial.printf("%d,%.5f,%.5f,%.5f\n", p, medias[p][0],
                  medias[p][1], medias[p][2]);
  posicion = 0;
}

static void medirPosicion() {
  double s[3] = {0, 0, 0};
  for (int i = 0; i < MUESTRAS; i++) {
    float a[3];
    leerG(a);
    for (int k = 0; k < 3; k++) s[k] += a[k];
    delay(5);
  }
  for (int k = 0; k < 3; k++) medias[posicion][k] = s[k] / MUESTRAS;
  Serial.printf("%s: %.4f %.4f %.4f g\n", POS[posicion],
                medias[posicion][0], medias[posicion][1],
                medias[posicion][2]);
  if (++posicion == 6) calcular();
  else Serial.printf("Pon la placa con %s y envía c\n", POS[posicion]);
}

void setup() {
  Serial.begin(115200);
  delay(1000);
  Wire.begin(PIN_SDA, PIN_SCL, 400000);
  if (!mpu.begin(0x68, &Wire)) {
    Serial.println("MPU6050: no contesta en 0x68");
    while (true) delay(1000);
  }
  mpu.setAccelerometerRange(MPU6050_RANGE_2_G);
  mpu.setFilterBandwidth(MPU6050_BAND_21_HZ);
  Serial.printf("Pon la placa con %s y envía c\n", POS[0]);
}

void loop() {
  if (Serial.available() && Serial.read() == 'c') medirPosicion();
  static uint32_t ultimo = 0;
  if (millis() - ultimo < 200) return;
  ultimo = millis();
  float a[3];
  leerG(a);
  for (int k = 0; k < 3; k++) a[k] = (a[k] - offset[k]) / escala[k];
  float m = sqrtf(a[0] * a[0] + a[1] * a[1] + a[2] * a[2]);
  float alabeo = degrees(atan2f(a[1], a[2]));
  float cabeceo = degrees(atan2f(-a[0], sqrtf(a[1] * a[1] +
                                               a[2] * a[2])));
  float incl = degrees(acosf(a[2] / m));
  Serial.printf("|a| = %.3f g  alabeo %6.1f°  cabeceo %6.1f°  "
                "inclinación %5.1f°\n", m, alabeo, cabeceo, incl);
}
