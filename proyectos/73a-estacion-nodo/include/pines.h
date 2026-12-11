// Pines de la estación 73a en cada variante. Evitan los pines de
// arranque y los de USB (anexo A). El esquema se dibuja con el C3.
#pragma once
#include <cstdint>

#if CONFIG_IDF_TARGET_ESP32
constexpr int8_t EPD_SCK = 18, EPD_MOSI = 23, EPD_CS = 5;
constexpr int8_t EPD_DC = 17, EPD_RST = 16, EPD_BUSY = 4;
constexpr int8_t I2C_SDA = 21, I2C_SCL = 22;
constexpr int8_t PIN_VBAT = 34;      // ADC1, solo entrada
#elif CONFIG_IDF_TARGET_ESP32S2 || CONFIG_IDF_TARGET_ESP32S3
constexpr int8_t EPD_SCK = 12, EPD_MOSI = 11, EPD_CS = 10;
constexpr int8_t EPD_DC = 9, EPD_RST = 8, EPD_BUSY = 7;
constexpr int8_t I2C_SDA = 4, I2C_SCL = 5;
constexpr int8_t PIN_VBAT = 1;       // ADC1 canal 0
#elif CONFIG_IDF_TARGET_ESP32C3
constexpr int8_t EPD_SCK = 4, EPD_MOSI = 6, EPD_CS = 7;
constexpr int8_t EPD_DC = 5, EPD_RST = 10, EPD_BUSY = 20;
constexpr int8_t I2C_SDA = 0, I2C_SCL = 1;
constexpr int8_t PIN_VBAT = 3;       // ADC1; el 2 es de arranque
#elif CONFIG_IDF_TARGET_ESP32C6
constexpr int8_t EPD_SCK = 6, EPD_MOSI = 7, EPD_CS = 18;
constexpr int8_t EPD_DC = 19, EPD_RST = 20, EPD_BUSY = 21;
constexpr int8_t I2C_SDA = 22, I2C_SCL = 23;
constexpr int8_t PIN_VBAT = 2;       // ADC1 canal 2
#endif
