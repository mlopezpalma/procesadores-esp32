// audio_libro.h — cadena de audio del capítulo 65: micrófono INMP441
// (I2S, 24 bits en ranuras de 32) y amplificador MAX98357 (I2S, 16
// bits estéreo) en dos controladores I2S (en C3, C6 y H2, dos canales
// del único), con el controlador de ESP-IDF 5.5 para elegir el tamaño
// de los búferes de DMA, que fija la latencia. El bus está en el
// capítulo «I2S, TDM y PDM».
#pragma once
#include <Arduino.h>
#include "driver/i2s_std.h"
#include "soc/soc_caps.h"

namespace audio {

struct Pines {
  int mic_bclk, mic_ws, mic_sd;     // INMP441 (L/R a GND: izquierdo)
  int amp_bclk, amp_ws, amp_din;    // MAX98357 (-1: sin salida)
};

// Un controlador por sentido donde hay dos (ESP32 y S3). En C3, C6 y
// H2 hay uno: entrada y salida son dos canales simplex del mismo.
constexpr i2s_port_t PUERTO_RX = I2S_NUM_0;
#if SOC_I2S_NUM > 1
constexpr i2s_port_t PUERTO_TX = I2S_NUM_1;
#else
constexpr i2s_port_t PUERTO_TX = I2S_NUM_0;
#endif

class Cadena {
 public:
  // bufs × tramas: el anillo de DMA de cada sentido (capítulo I2S)
  bool inicia(const Pines& p, uint32_t fs, int bufs, int tramas) {
    fs_ = fs;
    i2s_chan_config_t c =
        I2S_CHANNEL_DEFAULT_CONFIG(PUERTO_RX, I2S_ROLE_MASTER);
    c.dma_desc_num = bufs;
    c.dma_frame_num = tramas;
    if (i2s_new_channel(&c, nullptr, &rx_) != ESP_OK) return false;
    i2s_std_config_t m = {
        .clk_cfg = I2S_STD_CLK_DEFAULT_CONFIG(fs),
        .slot_cfg = I2S_STD_PHILIPS_SLOT_DEFAULT_CONFIG(
            I2S_DATA_BIT_WIDTH_32BIT, I2S_SLOT_MODE_MONO),
        .gpio_cfg = {I2S_GPIO_UNUSED, (gpio_num_t)p.mic_bclk,
                     (gpio_num_t)p.mic_ws, I2S_GPIO_UNUSED,
                     (gpio_num_t)p.mic_sd, {}}};
    m.slot_cfg.slot_mask = I2S_STD_SLOT_LEFT;
    if (i2s_channel_init_std_mode(rx_, &m) != ESP_OK) return false;
    if (p.amp_din >= 0) {
      c.id = PUERTO_TX;
      if (i2s_new_channel(&c, &tx_, nullptr) != ESP_OK) return false;
      i2s_std_config_t a = {
          .clk_cfg = I2S_STD_CLK_DEFAULT_CONFIG(fs),
          .slot_cfg = I2S_STD_PHILIPS_SLOT_DEFAULT_CONFIG(
              I2S_DATA_BIT_WIDTH_16BIT, I2S_SLOT_MODE_STEREO),
          .gpio_cfg = {I2S_GPIO_UNUSED, (gpio_num_t)p.amp_bclk,
                       (gpio_num_t)p.amp_ws, (gpio_num_t)p.amp_din,
                       I2S_GPIO_UNUSED, {}}};
      if (i2s_channel_init_std_mode(tx_, &a) != ESP_OK) return false;
      i2s_channel_enable(tx_);
    }
    return i2s_channel_enable(rx_) == ESP_OK;
  }

  // n muestras del micrófono en float (fondo de escala ±1). Espera a
  // que el DMA tenga un bloque: el ritmo lo marca el reloj del I2S.
  bool lee(float* x, int n) {
    size_t leidos = 0;
    if (n > MAX) n = MAX;
    i2s_channel_read(rx_, crudo_, n * 4, &leidos, portMAX_DELAY);
    for (int i = 0; i < n; i++)               // 24 bits útiles
      x[i] = (crudo_[i] >> 8) * (1.0f / 8388608.0f);
    return leidos == (size_t)n * 4;
  }

  // n muestras al amplificador: el mismo valor en los dos canales,
  // saturado a 16 bits
  bool escribe(const float* y, int n) {
    if (!tx_) return false;
    if (n > MAX) n = MAX;
    for (int i = 0; i < n; i++) {
      float v = y[i] * 32767.0f;
      v = v > 32767.0f ? 32767.0f : (v < -32768.0f ? -32768.0f : v);
      salida_[2 * i] = salida_[2 * i + 1] = (int16_t)lrintf(v);
    }
    size_t escritos = 0;
    i2s_channel_write(tx_, salida_, n * 4, &escritos, portMAX_DELAY);
    return escritos == (size_t)n * 4;
  }
  uint32_t fs() const { return fs_; }

  // Libera los controladores I2S (por ejemplo, para que otra
  // biblioteca use el amplificador)
  void termina() {
    for (i2s_chan_handle_t* h : {&rx_, &tx_}) {
      if (!*h) continue;
      i2s_channel_disable(*h);
      i2s_del_channel(*h);
      *h = nullptr;
    }
  }

  static constexpr int MAX = 1024;          // muestras por bloque

 private:
  i2s_chan_handle_t rx_ = nullptr, tx_ = nullptr;
  uint32_t fs_ = 48000;
  int32_t crudo_[MAX];
  int16_t salida_[2 * MAX];
};

}  // namespace audio
