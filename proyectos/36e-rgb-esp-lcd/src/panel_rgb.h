// Panel RGB de 800 × 480 del Waveshare ESP32-S3-Touch-LCD-4.3 con
// el controlador esp_lcd de ESP-IDF 5.5. Pines: variante
// waveshare_esp32_s3_touch_lcd_43 del núcleo 3.3.13; tiempos:
// ejemplo oficial de Waveshare (waveshare_rgb_lcd_port.h).
#pragma once
#include <esp_lcd_panel_ops.h>
#include <esp_lcd_panel_rgb.h>

constexpr int ANCHO = 800, ALTO = 480;
constexpr uint32_t PCLK_HZ = 16000000;      // 16 MHz
constexpr int HPW = 4, HBP = 8, HFP = 8;    // porches horizontales
constexpr int VPW = 4, VBP = 8, VFP = 8;    // porches verticales
constexpr int PIN_PCLK = 7, PIN_DE = 5;
constexpr int PIN_VSYNC = 3, PIN_HSYNC = 46;
// D0..D15 = B3..B7, G2..G7, R3..R7 (RGB565, 16 hilos)
constexpr int PIN_DATOS[16] = {14, 38, 18, 17, 10,       // azul
                               39, 0, 45, 48, 47, 21,    // verde
                               1, 2, 42, 41, 40};        // rojo

inline esp_lcd_panel_handle_t crearPanelRgb() {
  esp_lcd_rgb_panel_config_t c = {};
  c.clk_src = LCD_CLK_SRC_DEFAULT;
  c.timings.pclk_hz = PCLK_HZ;
  c.timings.h_res = ANCHO;
  c.timings.v_res = ALTO;
  c.timings.hsync_pulse_width = HPW;
  c.timings.hsync_back_porch = HBP;
  c.timings.hsync_front_porch = HFP;
  c.timings.vsync_pulse_width = VPW;
  c.timings.vsync_back_porch = VBP;
  c.timings.vsync_front_porch = VFP;
  c.timings.flags.pclk_active_neg = 1;      // dato al bajar PCLK
  c.data_width = 16;
  c.bits_per_pixel = 16;
  c.num_fbs = 1;                            // un fotograma: 768 000 B
  c.bounce_buffer_size_px = ANCHO * 10;     // 10 líneas en SRAM
  c.dma_burst_size = 64;
  c.hsync_gpio_num = PIN_HSYNC;
  c.vsync_gpio_num = PIN_VSYNC;
  c.de_gpio_num = PIN_DE;
  c.pclk_gpio_num = PIN_PCLK;
  c.disp_gpio_num = -1;
  for (int i = 0; i < 16; i++) c.data_gpio_nums[i] = PIN_DATOS[i];
  c.flags.fb_in_psram = 1;                  // no cabe en la SRAM
  esp_lcd_panel_handle_t panel = nullptr;
  ESP_ERROR_CHECK(esp_lcd_new_rgb_panel(&c, &panel));
  ESP_ERROR_CHECK(esp_lcd_panel_reset(panel));
  ESP_ERROR_CHECK(esp_lcd_panel_init(panel));
  return panel;
}
