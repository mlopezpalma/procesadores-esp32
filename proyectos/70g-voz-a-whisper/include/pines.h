// Pines de 70g: INMP441 (los del proyecto 71e) y la lámpara (LED por
// PWM, o la puerta de un MOSFET), los del proyecto 71f.
#pragma once
#include "audio_libro.h"
#if CONFIG_IDF_TARGET_ESP32
constexpr int PIN_BCLK = 26, PIN_WS = 25, PIN_DIN = 33, PIN_LUZ = 23;
#elif CONFIG_IDF_TARGET_ESP32S2
constexpr int PIN_BCLK = 5, PIN_WS = 6, PIN_DIN = 8, PIN_LUZ = 9;
#elif CONFIG_IDF_TARGET_ESP32S3
constexpr int PIN_BCLK = 5, PIN_WS = 6, PIN_DIN = 15, PIN_LUZ = 9;
#elif CONFIG_IDF_TARGET_ESP32C3
constexpr int PIN_BCLK = 4, PIN_WS = 5, PIN_DIN = 7, PIN_LUZ = 10;
#elif CONFIG_IDF_TARGET_ESP32C6
constexpr int PIN_BCLK = 18, PIN_WS = 19, PIN_DIN = 21, PIN_LUZ = 10;
#endif
constexpr audio::Pines PINES = {PIN_BCLK, PIN_WS, PIN_DIN, -1, -1, -1};
