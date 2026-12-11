// Pines del proyecto 65g: micrófono INMP441, amplificador MAX98357 y
// tarjeta microSD por SPI (capítulo «Memoria, archivos y bajo
// consumo»).
#pragma once
#include "audio_libro.h"
#if CONFIG_IDF_TARGET_ESP32
constexpr int PIN_MIC_BCLK = 26, PIN_MIC_WS = 25, PIN_MIC_SD = 33;
constexpr int PIN_AMP_BCLK = 27, PIN_AMP_WS = 13, PIN_AMP_DIN = 22;
constexpr int PIN_SD_SCK = 18, PIN_SD_MISO = 19, PIN_SD_MOSI = 23;
constexpr int PIN_SD_CS = 4;
#elif CONFIG_IDF_TARGET_ESP32S3
constexpr int PIN_MIC_BCLK = 5, PIN_MIC_WS = 6, PIN_MIC_SD = 15;
constexpr int PIN_AMP_BCLK = 16, PIN_AMP_WS = 17, PIN_AMP_DIN = 7;
constexpr int PIN_SD_SCK = 12, PIN_SD_MISO = 13, PIN_SD_MOSI = 11;
constexpr int PIN_SD_CS = 10;
#endif
constexpr audio::Pines PINES_MIC = {PIN_MIC_BCLK, PIN_MIC_WS,
                                    PIN_MIC_SD, -1, -1, -1};
