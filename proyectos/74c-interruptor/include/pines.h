// Pin del pulsador del interruptor 74c: en un pin LP (RTC) para
// despertar con EXT1 (GPIO7-14 en el H2, GPIO0-7 en el C6).
#pragma once
#include <cstdint>

#if CONFIG_IDF_TARGET_ESP32H2
constexpr uint8_t PIN_PULSADOR = 12;  // a GND; pull-up de 100 kΩ
#elif CONFIG_IDF_TARGET_ESP32C6
constexpr uint8_t PIN_PULSADOR = 2;
#endif
