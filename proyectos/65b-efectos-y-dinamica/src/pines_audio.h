// Pines de audio del capítulo 65: micrófono INMP441 y amplificador
// MAX98357 en dos controladores I2S distintos (ninguno de arranque,
// de flash, de PSRAM ni de USB).
#pragma once
#include "audio_libro.h"
#if CONFIG_IDF_TARGET_ESP32
constexpr int PIN_MIC_BCLK = 26, PIN_MIC_WS = 25, PIN_MIC_SD = 33;
constexpr int PIN_AMP_BCLK = 27, PIN_AMP_WS = 13, PIN_AMP_DIN = 22;
#elif CONFIG_IDF_TARGET_ESP32S3
constexpr int PIN_MIC_BCLK = 5, PIN_MIC_WS = 6, PIN_MIC_SD = 15;
constexpr int PIN_AMP_BCLK = 16, PIN_AMP_WS = 17, PIN_AMP_DIN = 7;
#endif
constexpr audio::Pines PINES = {PIN_MIC_BCLK, PIN_MIC_WS, PIN_MIC_SD,
                                PIN_AMP_BCLK, PIN_AMP_WS, PIN_AMP_DIN};
