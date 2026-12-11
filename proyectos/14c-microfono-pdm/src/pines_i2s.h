// Pines I2S del capítulo 14, uno por variante (ninguno de arranque,
// de flash ni de USB). BCLK = reloj de bit, WS = selección de
// palabra, DOUT = datos hacia el amplificador y DIN = datos del
// micrófono.
#pragma once
#if CONFIG_IDF_TARGET_ESP32
constexpr int PIN_BCLK = 26, PIN_WS = 25, PIN_DOUT = 22, PIN_DIN = 33;
#elif CONFIG_IDF_TARGET_ESP32S2
constexpr int PIN_BCLK = 5, PIN_WS = 6, PIN_DOUT = 7, PIN_DIN = 8;
#elif CONFIG_IDF_TARGET_ESP32S3
constexpr int PIN_BCLK = 5, PIN_WS = 6, PIN_DOUT = 7, PIN_DIN = 15;
#elif CONFIG_IDF_TARGET_ESP32C3
constexpr int PIN_BCLK = 4, PIN_WS = 5, PIN_DOUT = 6, PIN_DIN = 7;
#elif CONFIG_IDF_TARGET_ESP32C6
constexpr int PIN_BCLK = 18, PIN_WS = 19, PIN_DOUT = 20, PIN_DIN = 21;
#elif CONFIG_IDF_TARGET_ESP32H2
constexpr int PIN_BCLK = 10, PIN_WS = 11, PIN_DOUT = 12, PIN_DIN = 22;
#endif
// En modo PDM el reloj sale por WS y los datos entran por DIN
constexpr int PIN_PDM_CLK = PIN_WS, PIN_PDM_DIN = PIN_DIN;
