// Pines del asistente de voz. Los del I2S son los del capítulo 14
// (pines_i2s.h): BCLK y WS los comparten el micrófono INMP441 y el
// amplificador MAX98357. El pulsador para hablar va a GND con pull-up
// interno. Ninguno es pin de arranque, de flash ni de USB.
#pragma once
#if CONFIG_IDF_TARGET_ESP32
constexpr int PIN_BCLK = 26, PIN_WS = 25, PIN_DOUT = 22, PIN_DIN = 33;
constexpr int PIN_HABLAR = 27;
#elif CONFIG_IDF_TARGET_ESP32S2
constexpr int PIN_BCLK = 5, PIN_WS = 6, PIN_DOUT = 7, PIN_DIN = 8;
constexpr int PIN_HABLAR = 4;
#elif CONFIG_IDF_TARGET_ESP32S3
constexpr int PIN_BCLK = 5, PIN_WS = 6, PIN_DOUT = 7, PIN_DIN = 15;
constexpr int PIN_HABLAR = 4;
#elif CONFIG_IDF_TARGET_ESP32C3
constexpr int PIN_BCLK = 4, PIN_WS = 5, PIN_DOUT = 6, PIN_DIN = 7;
constexpr int PIN_HABLAR = 3;
#elif CONFIG_IDF_TARGET_ESP32C6
constexpr int PIN_BCLK = 18, PIN_WS = 19, PIN_DOUT = 20, PIN_DIN = 21;
constexpr int PIN_HABLAR = 2;
#endif
