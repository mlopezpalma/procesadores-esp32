// Pines I2C por variante: los mismos del capítulo 11. Ninguno es
// pin de arranque, de la flash ni del USB-JTAG (variantes.json).
#pragma once
#if CONFIG_IDF_TARGET_ESP32
constexpr int PIN_SDA = 21, PIN_SCL = 22;   // ESP32 DevKit
#elif CONFIG_IDF_TARGET_ESP32S2 || CONFIG_IDF_TARGET_ESP32S3
constexpr int PIN_SDA = 8, PIN_SCL = 9;
#elif CONFIG_IDF_TARGET_ESP32C3 || CONFIG_IDF_TARGET_ESP32C6
constexpr int PIN_SDA = 6, PIN_SCL = 7;     // 8 y 9 son de arranque
#elif CONFIG_IDF_TARGET_ESP32H2
constexpr int PIN_SDA = 12, PIN_SCL = 22;
#endif
