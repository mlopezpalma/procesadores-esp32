// Capítulo 64, proyecto 64e — Suavizar un acelerómetro: el eje Z de un
// MPU6050 leído a 1 kHz pasa por una media móvil de 16, un FIR de 41
// coeficientes (Hamming, 15 Hz) y un Butterworth de orden 2 a 15 Hz.
// Cada 10 ms imprime CSV para el trazador serie; al golpear la mesa se
// ve el retardo de cada filtro: (N − 1)/2 muestras en los FIR y un
// retardo que depende de la frecuencia en el IIR.
#include <Arduino.h>
#include <Wire.h>
#include "coef_filtros.h"
#include "dsp_libro.h"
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
constexpr uint32_t PERIODO_US = 1000;   // 1 kHz

float hMedia[16];                        // media móvil = FIR de 1/16
float memMedia[32], memFir[2 * FIR_ACEL_N];
dsp::FirF32 media, fir;
dsp::SosF32<1> butter;
TaskHandle_t tarea;
void IRAM_ATTR alTick() {
  BaseType_t c = pdFALSE;
  vTaskNotifyGiveFromISR(tarea, &c);
  portYIELD_FROM_ISR(c);
}

void setup() {
  Serial.begin(115200);
  delay(1000);
  Wire.begin(PIN_SDA, PIN_SCL, 400000);
  if (!mpu::iniciar(1, 0))               // filtro interno 1, 1 kHz
    Serial.println("No responde el MPU6050");
  for (float& h : hMedia) h = 1.0f / 16;
  media.inicia(hMedia, 16, memMedia);
  fir.inicia(FIR_ACEL_F32, FIR_ACEL_N, memFir);
  butter.inicia(SOS_ACEL_F32, SOS_ACEL_SECCIONES);
  tarea = xTaskGetCurrentTaskHandle();
  hw_timer_t* t = timerBegin(1000000);
  timerAttachInterrupt(t, &alTick);
  timerAlarm(t, PERIODO_US, true, 0);
  Serial.println("bruto_g,media16_g,fir41_g,butter2_g");
}

void loop() {
  ulTaskNotifyTake(pdTRUE, portMAX_DELAY);
  static int n = 0;
  float a[3], g[3];
  if (!mpu::leer(a, g)) return;
  const float ym = media.paso(a[2]), yf = fir.paso(a[2]);
  const float yb = butter.paso(a[2]);
  if (++n % 10 == 0)
    Serial.printf("%.4f,%.4f,%.4f,%.4f\n", a[2], ym, yf, yb);
}
