// Pines del bus SPI del capítulo 12, uno por variante.
// Se evitan los pines de arranque (strapping), los de la flash
// interna y los del USB-Serial/JTAG (investigacion/variantes.json).
#pragma once

#if CONFIG_IDF_TARGET_ESP32
constexpr int PIN_SCK = 18, PIN_MISO = 19, PIN_MOSI = 23, PIN_CS = 4;
#elif CONFIG_IDF_TARGET_ESP32S2
constexpr int PIN_SCK = 36, PIN_MISO = 37, PIN_MOSI = 35, PIN_CS = 34;
#elif CONFIG_IDF_TARGET_ESP32S3
constexpr int PIN_SCK = 12, PIN_MISO = 13, PIN_MOSI = 11, PIN_CS = 10;
#elif CONFIG_IDF_TARGET_ESP32C3
constexpr int PIN_SCK = 6, PIN_MISO = 5, PIN_MOSI = 7, PIN_CS = 10;
#elif CONFIG_IDF_TARGET_ESP32C6
constexpr int PIN_SCK = 6, PIN_MISO = 2, PIN_MOSI = 7, PIN_CS = 18;
#elif CONFIG_IDF_TARGET_ESP32H2
constexpr int PIN_SCK = 4, PIN_MISO = 0, PIN_MOSI = 5, PIN_CS = 1;
#else
#error "Variante sin pines SPI definidos en pines_spi.h"
#endif
