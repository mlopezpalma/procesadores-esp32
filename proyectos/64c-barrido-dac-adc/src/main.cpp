// Capítulo 64, proyecto 64c — Respuesta en frecuencia medida: el DAC
// genera senos a 8 kHz, un RC de 10 kΩ y 100 nF (antialiasing, corte
// ≈ 159 Hz) los lleva al ADC, que muestrea a 1 kHz, y dos filtros
// paso bajo de 50 Hz (FIR y Butterworth) los procesan. Para cada
// frecuencia se mide la amplitud por demodulación síncrona (como un
// amplificador lock-in). Con f > 500 Hz se ve el aliasing: la señal
// muestreada aparece en |f − k·1000| Hz. Solo ESP32 y S2 (tienen DAC).
#include <Arduino.h>
#include "coef_filtros.h"
#include "dsp_libro.h"

#if CONFIG_IDF_TARGET_ESP32
constexpr int PIN_DAC = 25;      // DAC canal 1
constexpr int PIN_ADC = 34;      // ADC1_CH6, solo entrada
#else
constexpr int PIN_DAC = 17;      // ESP32-S2: DAC canal 1
constexpr int PIN_ADC = 1;       // ADC1_CH0
#endif
constexpr uint32_t F_DAC = 8000; // Hz: actualización del DAC
constexpr int DIEZMO = 8;        // el ADC lee 1 de cada 8: fs = 1 kHz
constexpr float FS = F_DAC / DIEZMO;
constexpr int N_MED = 2000;      // muestras medidas (2 s) por punto

TaskHandle_t tarea = nullptr;
void IRAM_ATTR alTick() {        // 8 kHz: despierta la tarea
  BaseType_t cambiar = pdFALSE;
  vTaskNotifyGiveFromISR(tarea, &cambiar);
  portYIELD_FROM_ISR(cambiar);
}

// Amplitud de y a la frecuencia f (lock-in): 2·|Σ y·e^(−jωn)| / N
struct LockIn {
  double i = 0, q = 0;
  void suma(float y, float fase) {
    i += y * cosf(fase);
    q -= y * sinf(fase);
  }
  float amplitud(int n) const { return 2.0 * sqrt(i * i + q * q) / n; }
};

float pliega(float f) {          // frecuencia aparente tras muestrear
  float r = fmodf(f, FS);
  return r > FS / 2 ? FS - r : r;
}

void medir(float f) {
  dsp::FirF32 fir;
  static float mem[2 * FIR_50_N];
  dsp::SosF32<2> iir;
  fir.inicia(FIR_50_F32, FIR_50_N, mem);
  iir.inicia(SOS_50_F32, SOS_50_SECCIONES);
  LockIn crudo, lf, li;
  const float fa = pliega(f);
  const int total = N_MED + 500;           // 0,5 s de transitorio
  for (int n = 0; n < total * DIEZMO; n++) {
    ulTaskNotifyTake(pdTRUE, portMAX_DELAY);
    const float t = (float)n / F_DAC;
    dacWrite(PIN_DAC, 128 + (int)lroundf(100 * sinf(2 * M_PI * f * t)));
    if (n % DIEZMO) continue;
    const int m = n / DIEZMO;              // índice a 1 kHz
    const float v = (analogReadMilliVolts(PIN_ADC) - 1650) / 1000.0f;
    const float yf = fir.paso(v), yi = iir.paso(v);
    if (m < 500) continue;
    const float fase = 2 * M_PI * fa * (m / FS);
    crudo.suma(v, fase);
    lf.suma(yf, fase);
    li.suma(yi, fase);
  }
  const float a0 = crudo.amplitud(N_MED);
  Serial.printf("%.0f,%.0f,%.4f,%.2f,%.2f\n", f, fa, a0,
                20 * log10f(lf.amplitud(N_MED) / a0 + 1e-9f),
                20 * log10f(li.amplitud(N_MED) / a0 + 1e-9f));
}

void setup() {
  Serial.begin(115200);
  delay(1000);
  analogReadResolution(12);
  tarea = xTaskGetCurrentTaskHandle();
  hw_timer_t* t = timerBegin(1000000);     // API 3.x: 1 MHz
  timerAttachInterrupt(t, &alTick);
  timerAlarm(t, 1000000 / F_DAC, true, 0); // cada 125 µs
  Serial.println("f_hz,f_aparente_hz,amplitud_v,fir_db,butter_db");
  const float fs_[] = {5, 10, 20, 30, 40, 50, 60, 80, 100, 150, 200,
                       300, 400, 450, 600, 900, 1100};
  for (float f : fs_) medir(f);
  Serial.println("fin");
}

void loop() { delay(1000); }
