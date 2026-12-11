// Capítulo 21, proyecto 21c — Podómetro con un LIS3DH a 50 Hz.
// 1) módulo de la aceleración (no depende de cómo lleves la placa);
// 2) paso alto: se resta la media lenta, que es la gravedad;
// 3) paso bajo: se suaviza el temblor de la mano;
// 4) un paso es una subida por encima de U_ALTO tras haber bajado
//    de U_BAJO (histéresis), separada al menos 250 ms del anterior.
#include <Arduino.h>
#include <Wire.h>
#include <Adafruit_LIS3DH.h>

#if CONFIG_IDF_TARGET_ESP32
constexpr int PIN_SDA = 21, PIN_SCL = 22;
#elif CONFIG_IDF_TARGET_ESP32S2 || CONFIG_IDF_TARGET_ESP32S3
constexpr int PIN_SDA = 8, PIN_SCL = 9;
#elif CONFIG_IDF_TARGET_ESP32H2
constexpr int PIN_SDA = 12, PIN_SCL = 22;
#else  // C3 y C6: el 8 y el 9 son pines de arranque
constexpr int PIN_SDA = 6, PIN_SCL = 7;
#endif
constexpr uint32_t PERIODO_MS = 20;   // 50 Hz
constexpr float A_LENTA = 0.02f;      // paso alto: τ ≈ 1 s a 50 Hz
constexpr float A_RAPIDA = 0.3f;      // paso bajo: τ ≈ 56 ms
constexpr float U_ALTO = 0.12f;       // g (supuestos: ajústalos)
constexpr float U_BAJO = -0.05f;      // g
constexpr uint32_t PASO_MIN_MS = 250; // como mucho 4 pasos/s
constexpr float ZANCADA_M = 0.7f;     // supuesta: mide la tuya

Adafruit_LIS3DH lis;
float media = 1.0f, suave = 0.0f;
bool armado = true;
uint32_t pasos = 0, tUltimo = 0, tPrevio = 0;

void setup() {
  Serial.begin(115200);
  delay(1000);
  Wire.begin(PIN_SDA, PIN_SCL, 400000);
  if (!lis.begin(0x18)) {
    Serial.println("LIS3DH: no contesta en 0x18");
    while (true) delay(1000);
  }
  lis.setRange(LIS3DH_RANGE_4_G);
  lis.setDataRate(LIS3DH_DATARATE_50_HZ);
  Serial.println("Camina con la placa en la mano o en el bolsillo");
}

void loop() {
  static uint32_t proximo = millis();
  if ((int32_t)(millis() - proximo) < 0) return;
  proximo += PERIODO_MS;
  lis.read();
  float m = sqrtf(lis.x_g * lis.x_g + lis.y_g * lis.y_g +
                  lis.z_g * lis.z_g);
  media += A_LENTA * (m - media);          // gravedad (≈ 1 g)
  suave += A_RAPIDA * ((m - media) - suave);
  uint32_t ahora = millis();
  if (armado && suave > U_ALTO && ahora - tUltimo > PASO_MIN_MS) {
    pasos++;
    tPrevio = tUltimo;
    tUltimo = ahora;
    armado = false;
    float cadencia = tPrevio ? 60000.0f / (tUltimo - tPrevio) : 0;
    Serial.printf("paso %lu  cadencia %.0f pasos/min  %.1f m\n",
                  (unsigned long)pasos, cadencia, pasos * ZANCADA_M);
  } else if (!armado && suave < U_BAJO) {
    armado = true;                         // histéresis
  }
}
