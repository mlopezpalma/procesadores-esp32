// Configuración de LovyanGFX para una TFT ST7789 de 240 x 320 por SPI
// a 40 MHz (capítulo «TFT en color»; si salen píxeles sueltos, baja a
// 20 MHz). Solo escritura: la pantalla no comparte el bus.
#pragma once
#include <LovyanGFX.hpp>
#include "pines.h"

class LGFX : public lgfx::LGFX_Device {
  lgfx::Panel_ST7789 panel;
  lgfx::Bus_SPI bus;

 public:
  LGFX() {
    auto b = bus.config();
#if CONFIG_IDF_TARGET_ESP32
    b.spi_host = VSPI_HOST;
#else
    b.spi_host = SPI2_HOST;
#endif
    b.spi_mode = 0;
    b.freq_write = 40000000;
    b.pin_sclk = PIN_SCK;
    b.pin_mosi = PIN_MOSI;
    b.pin_miso = -1;
    b.pin_dc = PIN_DC;
    b.dma_channel = SPI_DMA_CH_AUTO;
    bus.config(b);
    panel.setBus(&bus);
    auto p = panel.config();
    p.pin_cs = PIN_CS;
    p.pin_rst = PIN_RST;
    p.panel_width = 240;
    p.panel_height = 320;
    p.invert = true;              // ST7789: si sale en negativo, false
    panel.config(p);
    setPanel(&panel);
  }
};
