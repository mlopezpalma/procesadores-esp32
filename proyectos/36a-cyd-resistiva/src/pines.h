// Pines de la pantalla ILI9341 y del táctil XPT2046.
// CYD (ESP32-2432S028R) y ESP32 con módulo de 2,8": los del CYD.
// ESP32-S3 con el módulo de 2,8" cableado a mano: los de abajo.
#pragma once
#include <cstdint>

#if CONFIG_IDF_TARGET_ESP32S3
constexpr int8_t LCD_SCK = 12, LCD_MOSI = 11, LCD_MISO = 13;
constexpr int8_t LCD_DC = 9, LCD_CS = 10, LCD_BL = 14;
constexpr int8_t T_CLK = 4, T_DIN = 5, T_DO = 6;    // táctil
constexpr int8_t T_CS = 7, T_IRQ = 15;
#else  // CYD: PINS.md de witnessmenow/ESP32-Cheap-Yellow-Display
constexpr int8_t LCD_SCK = 14, LCD_MOSI = 13, LCD_MISO = 12;
constexpr int8_t LCD_DC = 2, LCD_CS = 15, LCD_BL = 21;
constexpr int8_t T_CLK = 25, T_DIN = 32, T_DO = 39;
constexpr int8_t T_CS = 33, T_IRQ = 36;  // 36 y 39: solo entrada
#endif
constexpr uint32_t LCD_SPI_HZ = 40000000;  // 40 MHz (ver texto)
constexpr uint32_t T_SPI_HZ = 1000000;     // 1 MHz al XPT2046
// En el esquema de montaje (ESP32 o CYD): táctil en GPIO25 (CLK),
// GPIO32 (DIN), GPIO39 (DO), GPIO33 (CS) y GPIO36 (IRQ); luz en
// GPIO21.
