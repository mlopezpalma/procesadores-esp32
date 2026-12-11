// pines.h — conexiones del nodo 77a. El esquema se dibuja para el
// ESP32-C3; en las demás variantes son los del proyecto 69c.
#pragma once

#if CONFIG_IDF_TARGET_ESP32
constexpr int PIN_SDA = 21, PIN_SCL = 22, PIN_INT1 = 4;
constexpr int PIN_BATERIA = 34;   // ADC1, solo entrada
#elif CONFIG_IDF_TARGET_ESP32S2 || CONFIG_IDF_TARGET_ESP32S3
constexpr int PIN_SDA = 8, PIN_SCL = 9, PIN_INT1 = 4;
constexpr int PIN_BATERIA = 1;    // ADC1
#elif CONFIG_IDF_TARGET_ESP32C6
constexpr int PIN_SDA = 6, PIN_SCL = 7, PIN_INT1 = 2;
constexpr int PIN_BATERIA = 3;    // ADC1
#else  // ESP32-C3: 2, 8 y 9 son pines de arranque
constexpr int PIN_SDA = 6, PIN_SCL = 7, PIN_INT1 = 4;
constexpr int PIN_BATERIA = 3;    // ADC1_CH3
#endif
constexpr float DIVISOR_BATERIA = 2.0f;  // 1 MΩ + 1 MΩ
