// Capítulo 35 — Configuración de la pantalla TFT para LovyanGFX.
// Un panel de 240 x 320 por SPI: ST7789 o ILI9341 (PANEL_ILI9341).
// Los pines de SPI son los del capítulo 12; D/C, RST, la
// retroiluminación y el CS de la microSD se eligen fuera de los
// pines de arranque, de la flash y del USB.
#pragma once
#include <LovyanGFX.hpp>

#ifndef PANEL_ILI9341
#define PANEL_ILI9341 0          // 0 = ST7789, 1 = ILI9341
#endif

#if CONFIG_IDF_TARGET_ESP32
constexpr int PIN_SCK = 18, PIN_MOSI = 23, PIN_MISO = 19;
constexpr int PIN_CS = 4, PIN_DC = 27, PIN_RST = 33;
constexpr int PIN_BL = 32, PIN_SD_CS = 26;
#elif CONFIG_IDF_TARGET_ESP32S2
constexpr int PIN_SCK = 36, PIN_MOSI = 35, PIN_MISO = 37;
constexpr int PIN_CS = 34, PIN_DC = 33, PIN_RST = 18;
constexpr int PIN_BL = 21, PIN_SD_CS = 17;
#elif CONFIG_IDF_TARGET_ESP32S3
constexpr int PIN_SCK = 12, PIN_MOSI = 11, PIN_MISO = 13;
constexpr int PIN_CS = 10, PIN_DC = 14, PIN_RST = 21;
constexpr int PIN_BL = 47, PIN_SD_CS = 16;
#elif CONFIG_IDF_TARGET_ESP32C3
constexpr int PIN_SCK = 6, PIN_MOSI = 7, PIN_MISO = 5;
constexpr int PIN_CS = 10, PIN_DC = 4, PIN_RST = 3;
constexpr int PIN_BL = 1, PIN_SD_CS = 0;
#elif CONFIG_IDF_TARGET_ESP32C6
constexpr int PIN_SCK = 6, PIN_MOSI = 7, PIN_MISO = 2;
constexpr int PIN_CS = 18, PIN_DC = 19, PIN_RST = 20;
constexpr int PIN_BL = 21, PIN_SD_CS = 22;
#elif CONFIG_IDF_TARGET_ESP32H2
constexpr int PIN_SCK = 4, PIN_MOSI = 5, PIN_MISO = 0;
constexpr int PIN_CS = 1, PIN_DC = 2, PIN_RST = 3;
constexpr int PIN_BL = 10, PIN_SD_CS = 11;
#endif

// 40 MHz funciona en muchos módulos, pero supera la hoja de datos
// del ILI9341 (100 ns: 10 MHz) y del ST7789V (66 ns). Si la imagen
// sale con píxeles sueltos, baja a 26,67, 20 o 10 MHz.
constexpr uint32_t F_SPI = 40000000;

class LGFX : public lgfx::LGFX_Device {
#if PANEL_ILI9341
  lgfx::Panel_ILI9341 panel;
#else
  lgfx::Panel_ST7789 panel;
#endif
  lgfx::Bus_SPI bus;

 public:
  LGFX() {
    auto b = bus.config();
#if CONFIG_IDF_TARGET_ESP32
    b.spi_host = VSPI_HOST;      // SPI3: pines IO MUX 18, 19, 23
#else
    b.spi_host = SPI2_HOST;      // el SPI de uso general
#endif
    b.spi_mode = 0;
    b.freq_write = F_SPI;        // se redondea a 80 MHz / n
    b.freq_read = 16000000;
    b.spi_3wire = false;         // MISO propio (lo comparte la SD)
    b.use_lock = true;
    b.dma_channel = SPI_DMA_CH_AUTO;   // DMA para pushImageDMA
    b.pin_sclk = PIN_SCK;
    b.pin_mosi = PIN_MOSI;
    b.pin_miso = PIN_MISO;
    b.pin_dc = PIN_DC;
    bus.config(b);
    panel.setBus(&bus);

    auto p = panel.config();
    p.pin_cs = PIN_CS;
    p.pin_rst = PIN_RST;
    p.panel_width = 240;
    p.panel_height = 320;
    p.readable = false;          // no se lee la memoria del panel
#if PANEL_ILI9341
    p.invert = false;
#else
    p.invert = true;             // si sale en negativo, cámbialo
#endif
    p.rgb_order = false;         // si rojo y azul se cambian, true
    p.bus_shared = true;         // la microSD usa el mismo bus
    panel.config(p);
    setPanel(&panel);
  }
};
