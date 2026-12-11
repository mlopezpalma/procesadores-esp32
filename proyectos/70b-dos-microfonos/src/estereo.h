// Dos INMP441 en un solo bus I2S: el de L/R a GND habla en la mitad
// izquierda de cada trama y el de L/R a VDD en la derecha; el otro
// deja su salida SD en alta impedancia, así que comparten el cable.
// Salida mono al MAX98357 por el segundo controlador I2S.
#pragma once
#include <Arduino.h>
#include "driver/i2s_std.h"

class Estereo {
 public:
  bool inicia(int bclk, int ws, int sd, int abclk, int aws, int adin,
              uint32_t fs) {
    i2s_chan_config_t c =
        I2S_CHANNEL_DEFAULT_CONFIG(I2S_NUM_AUTO, I2S_ROLE_MASTER);
    c.dma_desc_num = 4;
    c.dma_frame_num = N;
    if (i2s_new_channel(&c, nullptr, &rx_) != ESP_OK) return false;
    i2s_std_config_t m = {
        .clk_cfg = I2S_STD_CLK_DEFAULT_CONFIG(fs),
        .slot_cfg = I2S_STD_PHILIPS_SLOT_DEFAULT_CONFIG(
            I2S_DATA_BIT_WIDTH_32BIT, I2S_SLOT_MODE_STEREO),
        .gpio_cfg = {I2S_GPIO_UNUSED, (gpio_num_t)bclk, (gpio_num_t)ws,
                     I2S_GPIO_UNUSED, (gpio_num_t)sd, {}}};
    if (i2s_channel_init_std_mode(rx_, &m) != ESP_OK) return false;
    if (i2s_new_channel(&c, &tx_, nullptr) != ESP_OK) return false;
    i2s_std_config_t a = {
        .clk_cfg = I2S_STD_CLK_DEFAULT_CONFIG(fs),
        .slot_cfg = I2S_STD_PHILIPS_SLOT_DEFAULT_CONFIG(
            I2S_DATA_BIT_WIDTH_16BIT, I2S_SLOT_MODE_STEREO),
        .gpio_cfg = {I2S_GPIO_UNUSED, (gpio_num_t)abclk,
                     (gpio_num_t)aws, (gpio_num_t)adin, I2S_GPIO_UNUSED,
                     {}}};
    if (i2s_channel_init_std_mode(tx_, &a) != ESP_OK) return false;
    return i2s_channel_enable(tx_) == ESP_OK &&
           i2s_channel_enable(rx_) == ESP_OK;
  }

  // n tramas: izq[] y der[] en float (fondo de escala ±1)
  void lee(float* izq, float* der, int n) {
    size_t leidos = 0;
    i2s_channel_read(rx_, crudo_, n * 8, &leidos, portMAX_DELAY);
    for (int i = 0; i < n; i++) {         // 24 bits útiles de 32
      izq[i] = (crudo_[2 * i] >> 8) * (1.0f / 8388608.0f);
      der[i] = (crudo_[2 * i + 1] >> 8) * (1.0f / 8388608.0f);
    }
  }

  void escribe(const float* y, int n) {   // mismo valor en L y R
    for (int i = 0; i < n; i++) {
      const float v = constrain(y[i], -1.0f, 1.0f) * 32767.0f;
      sal_[2 * i] = sal_[2 * i + 1] = (int16_t)lrintf(v);
    }
    size_t escritos = 0;
    i2s_channel_write(tx_, sal_, n * 4, &escritos, portMAX_DELAY);
  }
  static constexpr int N = 256;

 private:
  i2s_chan_handle_t rx_ = nullptr, tx_ = nullptr;
  int32_t crudo_[2 * N];
  int16_t sal_[2 * N];
};
