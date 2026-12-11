// Pines del GPS y de la medida de batería del 78a. Los de la radio
// los fija radio_placa.h (51a) y los comprueba envio.cpp.
#pragma once
#include <Arduino.h>

#if defined(PLACA_TBEAM)
// GPS integrado (variante tbeam de Meshtastic, como el 51c). La
// batería la mide el AXP192/AXP2101 de la placa: aquí no se lee.
constexpr int PIN_GPS_RX = 34, PIN_GPS_TX = 12;
constexpr int PIN_BATERIA = -1;
#else
// ESP32-S3-DevKitC: NEO-M8N en la UART1 y divisor de 1 MΩ + 1 MΩ con
// 100 nF en GPIO1 (ADC1, utilizable con la radio encendida)
constexpr int PIN_GPS_RX = 17, PIN_GPS_TX = 18;
constexpr int PIN_BATERIA = 1;
#endif
constexpr uint32_t GPS_BAUDIOS = 9600;    // de fábrica (u-blox)
