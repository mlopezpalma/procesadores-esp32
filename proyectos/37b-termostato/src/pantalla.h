// Clase LGFX para un ILI9341 de 320 × 240 por SPI (LovyanGFX).
// El táctil no lo lleva LovyanGFX: lo lee xpt2046.h por otro bus.
#pragma once
#include <LovyanGFX.hpp>
#include "pines.h"

class Pantalla : public lgfx::LGFX_Device {
  lgfx::Panel_ILI9341 panel;
  lgfx::Bus_SPI bus;
  lgfx::Light_PWM luz;

 public:
  Pantalla() {
    auto b = bus.config();
    b.spi_host = SPI2_HOST;        // HSPI en el ESP32, FSPI en S3
    b.spi_mode = 0;
    b.freq_write = LCD_SPI_HZ;
    b.freq_read = 16000000;
    b.dma_channel = SPI_DMA_CH_AUTO;
    b.pin_sclk = LCD_SCK;
    b.pin_mosi = LCD_MOSI;
    b.pin_miso = LCD_MISO;
    b.pin_dc = LCD_DC;
    bus.config(b);
    panel.setBus(&bus);

    auto p = panel.config();
    p.pin_cs = LCD_CS;
    p.pin_rst = -1;                // el CYD no saca el RESET
    p.panel_width = 240;
    p.panel_height = 320;
    p.readable = true;
    p.bus_shared = false;          // el táctil va por otro bus
    panel.config(p);

    auto l = luz.config();
    l.pin_bl = LCD_BL;
    l.freq = 12000;
    l.pwm_channel = 7;
    luz.config(l);
    panel.setLight(&luz);
    setPanel(&panel);
  }
};
