// 14e: los búferes circulares de DMA del I2S y su latencia.
// Prueba varias configuraciones (número de búferes × tramas por
// búfer) a 16 kHz. Para cada una mide el periodo entre dos avisos
// «búfer enviado» del DMA y la latencia de una muestra escrita con
// la cola llena: lo que tarda i2s_channel_write() en volver cuando
// el DMA ya tiene todos sus búferes ocupados.
#include <Arduino.h>
#include "driver/i2s_std.h"
#include "pines_i2s.h"

constexpr uint32_t FS = 16000;  // muestras por segundo
struct Config { uint32_t bufs, tramas; };
constexpr Config CONFIGS[] = {{2, 64}, {4, 64}, {6, 240}, {8, 511}};

i2s_chan_handle_t tx;
volatile uint32_t avisos = 0, tPrimero = 0, tUltimo = 0;

// Se ejecuta en la interrupción del DMA al acabar cada búfer
static bool IRAM_ATTR enviado(i2s_chan_handle_t, i2s_event_data_t*,
                              void*) {
  uint32_t t = (uint32_t)esp_timer_get_time();
  if (avisos == 0) tPrimero = t;
  tUltimo = t;
  avisos = avisos + 1;
  return false;
}

void probar(const Config& c) {
  i2s_chan_config_t canal = I2S_CHANNEL_DEFAULT_CONFIG(
      I2S_NUM_AUTO, I2S_ROLE_MASTER);
  canal.dma_desc_num = c.bufs;     // búferes del anillo
  canal.dma_frame_num = c.tramas;  // tramas por búfer
  ESP_ERROR_CHECK(i2s_new_channel(&canal, &tx, nullptr));
  i2s_std_config_t cfg = {
      .clk_cfg = I2S_STD_CLK_DEFAULT_CONFIG(FS),
      .slot_cfg = I2S_STD_PHILIPS_SLOT_DEFAULT_CONFIG(
          I2S_DATA_BIT_WIDTH_16BIT, I2S_SLOT_MODE_STEREO),
      .gpio_cfg = {.mclk = I2S_GPIO_UNUSED,
                   .bclk = (gpio_num_t)PIN_BCLK,
                   .ws = (gpio_num_t)PIN_WS,
                   .dout = (gpio_num_t)PIN_DOUT,
                   .din = I2S_GPIO_UNUSED,
                   .invert_flags = {}},
  };
  ESP_ERROR_CHECK(i2s_channel_init_std_mode(tx, &cfg));
  i2s_event_callbacks_t cb = {};
  cb.on_sent = enviado;
  ESP_ERROR_CHECK(
      i2s_channel_register_event_callback(tx, &cb, nullptr));
  ESP_ERROR_CHECK(i2s_channel_enable(tx));

  // 1) llenar la cola con silencio y medir el ritmo de los avisos
  static int16_t silencio[2 * 64];
  size_t escritos;
  for (int k = 0; k < 200; k++)
    i2s_channel_write(tx, silencio, sizeof(silencio), &escritos,
                      portMAX_DELAY);
  avisos = 0;
  delay(500);
  uint32_t n = avisos;
  float periodo = n > 1 ? (tUltimo - tPrimero) / (float)(n - 1) : 0;
  // 2) los 500 ms han vaciado la cola: se vuelve a llenar. Con la
  //    cola llena, una escritura espera a que se libere un búfer;
  //    lo escrito sonará tras todo lo que ya hay en la cola
  for (int k = 0; k < 200; k++)
    i2s_channel_write(tx, silencio, sizeof(silencio), &escritos,
                      portMAX_DELAY);
  uint32_t t0 = micros();
  i2s_channel_write(tx, silencio, 4, &escritos, portMAX_DELAY);
  uint32_t espera = micros() - t0;
  Serial.printf("%u x %3u tramas: aviso cada %7.0f us, write esperó"
                " %6lu us\n", (unsigned)c.bufs, (unsigned)c.tramas,
                periodo, (unsigned long)espera);
  i2s_channel_disable(tx);
  i2s_del_channel(tx);
}

void setup() {
  Serial.begin(115200);
  delay(500);
  Serial.printf("I2S a %lu Hz, 16 bits estéreo\n", (unsigned long)FS);
  for (const Config& c : CONFIGS) probar(c);
  Serial.println("Compara con la tabla del capítulo (cap14.py)");
}

void loop() { delay(1000); }
