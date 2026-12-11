// Pines del módulo GPS por variante (capítulo 23).
// RX del ESP32 <- TX del GPS; TX del ESP32 -> RX del GPS.
// Ninguno es pin de arranque, de flash ni de USB-JTAG
// (variantes.json); los del C3 no chocan con su SPI (4-7).
#pragma once
#include <Arduino.h>

#if CONFIG_IDF_TARGET_ESP32
constexpr int PIN_GPS_RX = 26, PIN_GPS_TX = 27;  // UART1 por la matriz
constexpr int PIN_PPS = 25;                      // pulso por segundo
#elif CONFIG_IDF_TARGET_ESP32S2
constexpr int PIN_GPS_RX = 18, PIN_GPS_TX = 17;
constexpr int PIN_PPS = 16;
#elif CONFIG_IDF_TARGET_ESP32S3
constexpr int PIN_GPS_RX = 4, PIN_GPS_TX = 5;
constexpr int PIN_PPS = 6;
#elif CONFIG_IDF_TARGET_ESP32C3
constexpr int PIN_GPS_RX = 3, PIN_GPS_TX = 10;
constexpr int PIN_PPS = 1;
#elif CONFIG_IDF_TARGET_ESP32C6
constexpr int PIN_GPS_RX = 2, PIN_GPS_TX = 3;
constexpr int PIN_PPS = 10;
#elif CONFIG_IDF_TARGET_ESP32H2
constexpr int PIN_GPS_RX = 10, PIN_GPS_TX = 11;
constexpr int PIN_PPS = 2;
#endif

constexpr uint32_t GPS_BAUDIOS = 9600;  // valor de fábrica (NEO-6M,
                                        // NEO-M8N y ATGM336H)
HardwareSerial &gpsSerie = Serial1;     // UART1 en todas las variantes
