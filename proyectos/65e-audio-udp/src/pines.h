// Pines del micrófono INMP441 (capítulo «I2S, TDM y PDM»); sin
// amplificador.
#pragma once
#include "audio_libro.h"
#if CONFIG_IDF_TARGET_ESP32
constexpr int PIN_MIC_BCLK = 26, PIN_MIC_WS = 25, PIN_MIC_SD = 33;
#elif CONFIG_IDF_TARGET_ESP32S3
constexpr int PIN_MIC_BCLK = 5, PIN_MIC_WS = 6, PIN_MIC_SD = 15;
#endif
constexpr audio::Pines PINES = {PIN_MIC_BCLK, PIN_MIC_WS, PIN_MIC_SD,
                                -1, -1, -1};
