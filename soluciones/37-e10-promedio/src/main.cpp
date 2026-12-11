// Ejercicio 37.10 — Como 37d, pero cada punto de la traza es la
// MEDIA de las d muestras que representa, no una de cada d: el
// promedio es un filtro paso bajo que evita el aliasing.
// Capítulo 37 — Osciloscopio sencillo: el ADC en modo continuo
// (DMA) a 20 kHz en el núcleo 0 busca el disparo y manda trazas de
// 300 puntos; LVGL las dibuja en el núcleo 1. Señal de prueba: un
// PWM de 1 kHz por un filtro RC hasta la entrada del ADC.
#include <Arduino.h>
#include <esp_adc/adc_continuous.h>
#include "disparo.h"
#include "lv_puerto.h"
#include "ui_osciloscopio.h"

#if CONFIG_IDF_TARGET_ESP32
constexpr int PIN_ADC = 35, PIN_PRUEBA = 27;   // CYD: conector P3
#else
constexpr int PIN_ADC = 1, PIN_PRUEBA = 2;
#endif
constexpr uint32_t FS_HZ = 20000;              // muestras por segundo
constexpr size_t BLOQUE = 4096;                // muestras por análisis
QueueHandle_t colaTrazas;
volatile int nivelDisparo = 2048;              // lo cambia la interfaz
volatile int diezmado = 1;                     // base de tiempo

adc_continuous_handle_t iniciarAdc() {
  adc_continuous_handle_t h;
  adc_continuous_handle_cfg_t hc = {};
  hc.max_store_buf_size = 8192;
  hc.conv_frame_size = 1024;
  ESP_ERROR_CHECK(adc_continuous_new_handle(&hc, &h));
  adc_unit_t unidad;
  adc_channel_t canal;
  ESP_ERROR_CHECK(
      adc_continuous_io_to_channel(PIN_ADC, &unidad, &canal));
  adc_digi_pattern_config_t patron = {};
  patron.atten = ADC_ATTEN_DB_12;              // hasta ≈ 3,1 V
  patron.channel = canal;
  patron.unit = unidad;
  patron.bit_width = SOC_ADC_DIGI_MAX_BITWIDTH;
  adc_continuous_config_t c = {};
  c.pattern_num = 1;
  c.adc_pattern = &patron;
  c.sample_freq_hz = FS_HZ;
  c.conv_mode = ADC_CONV_SINGLE_UNIT_1;
#if CONFIG_IDF_TARGET_ESP32
  c.format = ADC_DIGI_OUTPUT_FORMAT_TYPE1;
#else
  c.format = ADC_DIGI_OUTPUT_FORMAT_TYPE2;
#endif
  ESP_ERROR_CHECK(adc_continuous_config(h, &c));
  ESP_ERROR_CHECK(adc_continuous_start(h));
  return h;
}

// Núcleo 0: llena un bloque, busca el disparo donde aún quepa la
// traza entera detrás y copia PUNTOS muestras diezmadas.
void tareaAdc(void*) {
  adc_continuous_handle_t h = iniciarAdc();
  static uint8_t crudo[1024];
  static adc_continuous_data_t dato[1024 / SOC_ADC_DIGI_RESULT_BYTES];
  static uint16_t bloque[BLOQUE];
  size_t n = 0;
  for (;;) {
    uint32_t leidos = 0, m = 0;
    if (adc_continuous_read(h, crudo, sizeof crudo, &leidos, 100))
      continue;
    adc_continuous_parse_data(h, crudo, leidos, dato, &m);
    for (uint32_t i = 0; i < m && n < BLOQUE; i++) {
      if (dato[i].valid) bloque[n++] = dato[i].raw_data;
    }
    if (n < BLOQUE) continue;
    n = 0;
    Traza t;
    const int d = diezmado;
    const size_t ventana = BLOQUE - (size_t)PUNTOS * d;
    long k = buscarDisparo(bloque, ventana, nivelDisparo, 40);
    t.disparada = k >= 0;
    if (k < 0) k = 0;                          // sin disparo: libre
    for (int i = 0; i < PUNTOS; i++) {     // media de d muestras
      uint32_t suma = 0;
      for (int j = 0; j < d; j++) suma += bloque[k + i * d + j];
      t.y[i] = suma / d;
    }
    t.hz = frecuenciaHz(bloque, BLOQUE, nivelDisparo, 40, FS_HZ);
    t.usPorPunto = 1e6f * d / FS_HZ;
    xQueueOverwrite(colaTrazas, &t);           // solo la última
  }
}

void setup() {
  Serial.begin(115200);
  ledcAttach(PIN_PRUEBA, 1000, 8);             // 1 kHz, 8 bits
  ledcWrite(PIN_PRUEBA, 128);                  // 50 %
  colaTrazas = xQueueCreate(1, sizeof(Traza));
  lvPuertoIniciar();
  uiOsciloscopioCrear(colaTrazas, &nivelDisparo, &diezmado);
  xTaskCreatePinnedToCore(tareaAdc, "adc", 6144, nullptr, 3,
                          nullptr, 0);
}

void loop() {
  const uint32_t espera = lv_timer_handler();
  delay(espera < 5 ? espera : 5);
}
