// Pines del sensor 74a. El contacto tiene que estar en un pin LP
// (RTC) para despertar del deep sleep: GPIO7-14 en el H2 y GPIO0-7
// en el C6 (rtc_io_channel.h de ESP-IDF 5.5.6).
#pragma once
#include <cstdint>

#if CONFIG_IDF_TARGET_ESP32H2
constexpr uint8_t PIN_SDA = 10, PIN_SCL = 11;   // AHT20, como el 47a
constexpr uint8_t PIN_CONTACTO = 12;  // reed a GND, pull-up de 1 MΩ
constexpr uint8_t PIN_VBAT = 1;       // ADC1, divisor 1 MΩ + 1 MΩ
#elif CONFIG_IDF_TARGET_ESP32C6
constexpr uint8_t PIN_SDA = 10, PIN_SCL = 11;
constexpr uint8_t PIN_CONTACTO = 3;
constexpr uint8_t PIN_VBAT = 1;
#endif
constexpr uint8_t PIN_BOTON = 9;      // BOOT al despertar: de fábrica
