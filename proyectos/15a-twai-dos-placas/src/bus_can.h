// Pines del transceptor SN65HVD230 y temporización del bit CAN a
// 500 kbit/s con el punto de muestreo en el 87,5 % (capítulo 15).
#pragma once
#include "driver/twai.h"

#if CONFIG_IDF_TARGET_ESP32
constexpr gpio_num_t PIN_TX = GPIO_NUM_21, PIN_RX = GPIO_NUM_22;
#elif CONFIG_IDF_TARGET_ESP32S2
constexpr gpio_num_t PIN_TX = GPIO_NUM_9, PIN_RX = GPIO_NUM_10;
#elif CONFIG_IDF_TARGET_ESP32S3 || CONFIG_IDF_TARGET_ESP32C3
constexpr gpio_num_t PIN_TX = GPIO_NUM_4, PIN_RX = GPIO_NUM_5;
#elif CONFIG_IDF_TARGET_ESP32C6
constexpr gpio_num_t PIN_TX = GPIO_NUM_2, PIN_RX = GPIO_NUM_3;
#elif CONFIG_IDF_TARGET_ESP32H2
constexpr gpio_num_t PIN_TX = GPIO_NUM_0, PIN_RX = GPIO_NUM_1;
#endif

constexpr uint32_t BITRATE = 500000;  // bit/s

// Bit = 1 TQ de sincronización + TSEG1 + TSEG2; muestreo tras TSEG1.
// Los números salen de calculos/cap15.py.
#if SOC_TWAI_CLK_SUPPORT_XTAL
// cristal de 40 MHz (C6) o 32 MHz (H2): TQ de 250 ns, 8 TQ por bit,
// muestreo en (1 + 6) / 8 = 87,5 %
inline twai_timing_config_t temporizacion() {
  twai_timing_config_t t = {};
  t.clk_src = TWAI_CLK_SRC_DEFAULT;
  t.quanta_resolution_hz = 4000000;
  t.tseg_1 = 6;
  t.tseg_2 = 1;
  t.sjw = 1;
  return t;
}
#else
// reloj APB de 80 MHz (ESP32, S2, S3, C3): TQ de 125 ns, 16 TQ
// por bit, muestreo en (1 + 13) / 16 = 87,5 %
inline twai_timing_config_t temporizacion() {
  twai_timing_config_t t = {};
  t.clk_src = TWAI_CLK_SRC_DEFAULT;
  t.quanta_resolution_hz = 8000000;
  t.tseg_1 = 13;
  t.tseg_2 = 2;
  t.sjw = 2;
  return t;
}
#endif

// Instala y arranca el driver; true si todo va bien
inline bool arrancarCan(twai_mode_t modo, const twai_filter_config_t& f,
                        uint32_t alertas = TWAI_ALERT_NONE) {
  twai_general_config_t g = TWAI_GENERAL_CONFIG_DEFAULT(PIN_TX, PIN_RX,
                                                        modo);
  g.rx_queue_len = 32;
  g.alerts_enabled = alertas;
  twai_timing_config_t t = temporizacion();
  if (twai_driver_install(&g, &t, &f) != ESP_OK) return false;
  return twai_start() == ESP_OK;
}
