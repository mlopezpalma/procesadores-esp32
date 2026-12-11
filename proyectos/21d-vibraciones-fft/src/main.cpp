// Capítulo 21, proyecto 21d — Espectro de vibraciones. El ICM-42688-P
// mide a 1 kHz con su propio reloj y avisa por INT1 de cada dato
// nuevo; una tarea lo lee y guarda 1024 muestras del eje z. Después,
// ventana de Hann, FFT y los tres picos más altos. La orden «a» baja
// la frecuencia a 200 Hz para ver el aliasing; «b» vuelve a 1 kHz.
#include <Arduino.h>
#include <Wire.h>
#include <ICM42688.h>
#include "fft.h"

#if CONFIG_IDF_TARGET_ESP32
constexpr int PIN_SDA = 21, PIN_SCL = 22;
#elif CONFIG_IDF_TARGET_ESP32S2 || CONFIG_IDF_TARGET_ESP32S3
constexpr int PIN_SDA = 8, PIN_SCL = 9;
#elif CONFIG_IDF_TARGET_ESP32H2
constexpr int PIN_SDA = 12, PIN_SCL = 22;
#else  // C3 y C6: el 8 y el 9 son pines de arranque
constexpr int PIN_SDA = 6, PIN_SCL = 7;
#endif
#if CONFIG_IDF_TARGET_ESP32C6
constexpr int PIN_INT1 = 2;  // en el C6, el 4 es pin de arranque
#else
constexpr int PIN_INT1 = 4;  // INT1 del ICM-42688-P
#endif
constexpr int N = 1024;      // muestras por espectro

ICM42688 icm(Wire, 0x68);
float re[N], im[N];
float fs = 1000.0f;          // Hz, la del sensor
TaskHandle_t tarea = nullptr;

static void IRAM_ATTR datoListo() {
  BaseType_t d = pdFALSE;
  vTaskNotifyGiveFromISR(tarea, &d);
  portYIELD_FROM_ISR(d);
}

static void espectro() {
  float suma = 0;
  for (int i = 0; i < N; i++) suma += re[i];
  for (int i = 0; i < N; i++) {             // sin media y con Hann
    float w = 0.5f - 0.5f * cosf(2 * float(M_PI) * i / (N - 1));
    re[i] = (re[i] - suma / N) * w;
    im[i] = 0;
  }
  fft(re, im, N);
  float amp[N / 2];
  for (int k = 0; k < N / 2; k++)           // amplitud de pico (g)
    amp[k] = 4.0f * sqrtf(re[k] * re[k] + im[k] * im[k]) / N;
  Serial.printf("fs = %.0f Hz, resolución %.2f Hz. Picos:\n", fs,
                fs / N);
  for (int p = 0; p < 3; p++) {             // los 3 mayores máximos
    int kmax = 1;
    for (int k = 2; k < N / 2 - 1; k++)
      if (amp[k] > amp[kmax]) kmax = k;
    Serial.printf("  %7.1f Hz  %6.1f mg\n", kmax * fs / N,
                  amp[kmax] * 1000);
    for (int k = max(1, kmax - 3); k <= min(N / 2 - 1, kmax + 3); k++)
      amp[k] = 0;                           // borra el pico y vecinos
  }
}

void setup() {
  Serial.begin(115200);
  delay(1000);
  tarea = xTaskGetCurrentTaskHandle();
  Wire.begin(PIN_SDA, PIN_SCL, 400000);
  if (icm.begin() < 0) {
    Serial.println("ICM-42688-P: no contesta en 0x68");
    while (true) delay(1000);
  }
  icm.setAccelFS(ICM42688::gpm4);
  icm.setAccelODR(ICM42688::odr1k);
  icm.enableDataReadyInterrupt();           // INT1: dato nuevo
  pinMode(PIN_INT1, INPUT);
  attachInterrupt(PIN_INT1, datoListo, RISING);
}

void loop() {
  if (Serial.available()) {
    char c = Serial.read();
    if (c == 'a') { icm.setAccelODR(ICM42688::odr200); fs = 200; }
    if (c == 'b') { icm.setAccelODR(ICM42688::odr1k); fs = 1000; }
  }
  uint32_t t0 = micros();
  for (int i = 0; i < N; i++) {
    if (!ulTaskNotifyTake(pdTRUE, pdMS_TO_TICKS(50))) {
      Serial.println("Sin interrupción de dato listo: revisa INT1");
      return;
    }
    icm.getAGT();
    re[i] = icm.accZ();                     // en g
  }
  float medida = N * 1e6f / (micros() - t0);
  Serial.printf("Frecuencia de muestreo medida: %.1f Hz\n", medida);
  espectro();
}
