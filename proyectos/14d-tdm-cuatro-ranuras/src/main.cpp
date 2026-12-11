// 14d: TDM de cuatro ranuras con el driver i2s_tdm de ESP-IDF.
// Formato PCM de trama corta: WS es un pulso de un BCLK al empezar
// cada trama y las cuatro ranuras de 16 bits van seguidas. Cada
// ranura lleva un valor reconocible para verlo con el analizador:
//   ranura 0: 0x1000 + n   ranura 1: 0x2000 + n
//   ranura 2: 0x4000 + n   ranura 3: 0x8000 + n   (n = 0..255)
#include <Arduino.h>
#include "driver/i2s_tdm.h"
#include "pines_i2s.h"

constexpr uint32_t FS = 16000;  // tramas por segundo
constexpr int RANURAS = 4;
constexpr size_t TRAMAS = 64;   // tramas por escritura

i2s_chan_handle_t tx;
int16_t bloque[RANURAS * TRAMAS];
uint8_t n = 0;

void setup() {
  Serial.begin(115200);
  delay(500);
  i2s_chan_config_t canal = I2S_CHANNEL_DEFAULT_CONFIG(
      I2S_NUM_AUTO, I2S_ROLE_MASTER);
  ESP_ERROR_CHECK(i2s_new_channel(&canal, &tx, nullptr));
  i2s_tdm_config_t cfg = {
      .clk_cfg = I2S_TDM_CLK_DEFAULT_CONFIG(FS),
      .slot_cfg = I2S_TDM_PCM_SHORT_SLOT_DEFAULT_CONFIG(
          I2S_DATA_BIT_WIDTH_16BIT, I2S_SLOT_MODE_STEREO,
          (i2s_tdm_slot_mask_t)(I2S_TDM_SLOT0 | I2S_TDM_SLOT1 |
                                I2S_TDM_SLOT2 | I2S_TDM_SLOT3)),
      .gpio_cfg = {.mclk = I2S_GPIO_UNUSED,
                   .bclk = (gpio_num_t)PIN_BCLK,
                   .ws = (gpio_num_t)PIN_WS,
                   .dout = (gpio_num_t)PIN_DOUT,
                   .din = I2S_GPIO_UNUSED,
                   .invert_flags = {}},
  };
  ESP_ERROR_CHECK(i2s_channel_init_tdm_mode(tx, &cfg));
  ESP_ERROR_CHECK(i2s_channel_enable(tx));
  // BCLK = FS · ranuras · 16 bits
  Serial.printf("TDM: %d ranuras, BCLK = %lu Hz en GPIO%d\n", RANURAS,
                (unsigned long)(FS * RANURAS * 16), PIN_BCLK);
}

void loop() {
  for (size_t t = 0; t < TRAMAS; t++, n++) {
    bloque[RANURAS * t + 0] = (int16_t)(0x1000 + n);
    bloque[RANURAS * t + 1] = (int16_t)(0x2000 + n);
    bloque[RANURAS * t + 2] = (int16_t)(0x4000 + n);
    bloque[RANURAS * t + 3] = (int16_t)(0x8000 + n);
  }
  size_t escritos = 0;
  i2s_channel_write(tx, bloque, sizeof(bloque), &escritos,
                    portMAX_DELAY);
}
