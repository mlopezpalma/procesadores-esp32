// Pines del analizador de espectro 65c: micrófono INMP441 y pantalla
// TFT de 240 x 320 por SPI (capítulo «TFT en color»). En el ESP32, RST
// pasa al 21 porque el 33 es el SD del micrófono.
#pragma once
#include "audio_libro.h"
#if CONFIG_IDF_TARGET_ESP32
constexpr int PIN_MIC_BCLK = 26, PIN_MIC_WS = 25, PIN_MIC_SD = 33;
constexpr int PIN_SCK = 18, PIN_MOSI = 23, PIN_CS = 4, PIN_DC = 27;
constexpr int PIN_RST = 21, PIN_BL = 32;
#elif CONFIG_IDF_TARGET_ESP32S3
constexpr int PIN_MIC_BCLK = 5, PIN_MIC_WS = 6, PIN_MIC_SD = 15;
constexpr int PIN_SCK = 12, PIN_MOSI = 11, PIN_CS = 10, PIN_DC = 14;
constexpr int PIN_RST = 21, PIN_BL = 47;
#endif
constexpr audio::Pines PINES = {PIN_MIC_BCLK, PIN_MIC_WS, PIN_MIC_SD,
                                -1, -1, -1};   // sin amplificador
