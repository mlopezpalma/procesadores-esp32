// Capítulo 64, proyecto 64b — Ciclos por muestra: implementación propia
// (dsp_libro.h) frente a ESP-DSP 1.8.2, que viene precompilada en el
// núcleo 3.3.13 (#include "esp_dsp.h", sin lib_deps). Mide con el
// contador de ciclos de la CPU un FIR de 48 coeficientes, un biquad
// y una FFT de 1024 puntos, y comprueba que las dos versiones dan lo
// mismo. En el S3, ESP-DSP usa sus versiones «aes3», en ensamblador.
#include <Arduino.h>
#include <esp_cpu.h>
#include "coef_filtros.h"
#include "dsp_libro.h"
#include "esp_dsp.h"

constexpr int N = 1024;                 // muestras por bloque
constexpr int TAPS = FIR_REMEZ48_N;     // 48: múltiplo de 4 (S3)
alignas(16) float h48[TAPS];            // copia en RAM, alineada a 16
alignas(16) float x[N], yp[N], ye[N];
alignas(16) float retardo[TAPS + 4];    // ESP-DSP pide N + 4
float memP[2 * TAPS];
alignas(16) float fftE[2 * N];          // complejos intercalados
float fftR[N], fftI[N];

// Ciclos medios por muestra de f(), repetida 4 veces (la primera
// llena la caché de instrucciones y no cuenta)
template <typename F>
float ciclos(F f) {
  f();
  const uint32_t c0 = esp_cpu_get_cycle_count();
  for (int r = 0; r < 4; r++) f();
  return (esp_cpu_get_cycle_count() - c0) / (4.0f * N);
}

float difMax(const float* a, const float* b, int n) {
  float m = 0;
  for (int i = 0; i < n; i++) m = fmaxf(m, fabsf(a[i] - b[i]));
  return m;
}

void setup() {
  Serial.begin(115200);
  delay(1000);
  for (int k = 0; k < TAPS; k++)
    h48[k] = FIR_REMEZ48_F32[k];
  for (int i = 0; i < N; i++)            // dos tonos y algo de ruido
    x[i] = 0.4f * sinf(0.3f * i) + 0.3f * sinf(2.1f * i) +
           0.01f * ((esp_random() & 1023) / 512.0f - 1.0f);
  Serial.printf("64b: %lu MHz\n", (unsigned long)getCpuFrequencyMhz());

  // --- FIR: propio frente a dsps_fir_f32
  dsp::FirF32 propio;
  fir_f32_t esp;
  const float cp = ciclos([&] {
    propio.inicia(h48, TAPS, memP);
    propio.bloque(x, yp, N);
  });
  const float ce = ciclos([&] {
    dsps_fir_init_f32(&esp, h48, retardo, TAPS);
    dsps_fir_f32(&esp, x, ye, N);
  });
  Serial.printf("FIR %d coef.: propio %.1f ciclos/muestra, ESP-DSP "
                "%.1f; dif. max. %.2e\n", TAPS, cp, ce,
                difMax(yp, ye, N));

  // --- biquad: forma directa II traspuesta frente a dsps_biquad_f32
  dsp::BiquadF32 bq;
  float w[2];
  float coef[5];
  memcpy(coef, SOS_BUTTER_F32[0], sizeof(coef));
  const float bp = ciclos([&] {
    bq.coeficientes(coef);
    bq.reinicia();
    for (int i = 0; i < N; i++) yp[i] = bq.paso(x[i]);
  });
  const float be = ciclos([&] {
    w[0] = w[1] = 0;
    dsps_biquad_f32(x, ye, N, coef, w);
  });
  Serial.printf("Biquad: propio %.1f ciclos/muestra, ESP-DSP %.1f; "
                "dif. max. %.2e\n", bp, be, difMax(yp, ye, N));

  // --- FFT de 1024 puntos: ciclos por FFT entera / N
  dsps_fft2r_init_fc32(NULL, CONFIG_DSP_MAX_FFT_SIZE);
  const float fp = ciclos([&] {
    for (int i = 0; i < N; i++) { fftR[i] = x[i]; fftI[i] = 0; }
    dsp::fft(fftR, fftI, N);
  });
  const float fe = ciclos([&] {
    for (int i = 0; i < N; i++) { fftE[2*i] = x[i]; fftE[2*i+1] = 0; }
    dsps_fft2r_fc32(fftE, N);
    dsps_bit_rev_fc32(fftE, N);
  });
  float dif = 0;
  for (int i = 0; i < N; i++)
    dif = fmaxf(dif, fabsf(fftR[i] - fftE[2 * i]));
  Serial.printf("FFT %d: propia %.0f ciclos (%.1f/muestra), ESP-DSP "
                "%.0f (%.1f/muestra); dif. max. %.2e\n", N, fp * N, fp,
                fe * N, fe, dif);
}

void loop() { delay(1000); }
