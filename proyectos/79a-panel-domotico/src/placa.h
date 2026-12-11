// Waveshare ESP32-S3-Touch-LCD-4.3: lo que no es el panel RGB.
// I2C compartido por el GT911 y el expansor CH422G, que lleva la
// retroiluminación y los RESET (capítulo «Pantallas táctiles»).
#pragma once
#include <Arduino.h>

constexpr int8_t SDA_I2C = 8, SCL_I2C = 9;  // GT911 y CH422G
constexpr int8_t TP_INT = 4;                // interrupción del GT911
constexpr uint8_t CH422G_MODO = 0x24, CH422G_SALIDA = 0x38;
constexpr uint8_t EXIO_TP_RST = 1, EXIO_BL = 2, EXIO_LCD_RST = 3;
constexpr uint8_t EXIO_SD_CS = 4;

// Saca el táctil y el LCD de RESET y enciende la luz. El GT911
// elige la dirección 0x5D porque INT está bajo durante su RESET.
void placaIniciar();
// Enciende o apaga la retroiluminación (salvapantallas).
void placaLuz(bool encendida);
