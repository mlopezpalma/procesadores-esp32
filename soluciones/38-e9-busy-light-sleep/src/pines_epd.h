// Pines del módulo de tinta electrónica de 2,9" (SSD1680) y del
// I2C del sensor, por variante. Evitan los pines de arranque y USB.
#pragma once
#include <cstdint>

#if CONFIG_IDF_TARGET_ESP32
constexpr int8_t EPD_SCK = 18, EPD_MOSI = 23, EPD_CS = 5;
constexpr int8_t EPD_DC = 17, EPD_RST = 16, EPD_BUSY = 4;
constexpr int8_t I2C_SDA = 21, I2C_SCL = 22;
#elif CONFIG_IDF_TARGET_ESP32S2 || CONFIG_IDF_TARGET_ESP32S3
constexpr int8_t EPD_SCK = 12, EPD_MOSI = 11, EPD_CS = 10;
constexpr int8_t EPD_DC = 9, EPD_RST = 8, EPD_BUSY = 7;
constexpr int8_t I2C_SDA = 4, I2C_SCL = 5;
#elif CONFIG_IDF_TARGET_ESP32C3
constexpr int8_t EPD_SCK = 4, EPD_MOSI = 6, EPD_CS = 7;
constexpr int8_t EPD_DC = 5, EPD_RST = 10, EPD_BUSY = 3;
constexpr int8_t I2C_SDA = 0, I2C_SCL = 1;
#elif CONFIG_IDF_TARGET_ESP32C6
constexpr int8_t EPD_SCK = 6, EPD_MOSI = 7, EPD_CS = 18;
constexpr int8_t EPD_DC = 19, EPD_RST = 20, EPD_BUSY = 21;
constexpr int8_t I2C_SDA = 22, I2C_SCL = 23;
#elif CONFIG_IDF_TARGET_ESP32H2
constexpr int8_t EPD_SCK = 4, EPD_MOSI = 5, EPD_CS = 1;
constexpr int8_t EPD_DC = 0, EPD_RST = 10, EPD_BUSY = 11;
constexpr int8_t I2C_SDA = 12, I2C_SCL = 22;
#endif
// Esquema de montaje (ESP32): GPIO23 DIN, GPIO18 CLK, GPIO5 CS,
// GPIO17 DC, GPIO16 RST y GPIO4 BUSY; BME280 en GPIO21 y GPIO22.
