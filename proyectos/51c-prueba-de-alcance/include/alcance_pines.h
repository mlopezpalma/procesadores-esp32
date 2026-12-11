// GPS y tarjeta microSD de cada placa para la prueba de alcance.
// La SD va en un segundo bus SPI para no compartir el de la radio.
#pragma once

#if defined(PLACA_TBEAM)
// GPS integrado (GPS_RX_PIN 34 y GPS_TX_PIN 12 de la variante tbeam de
// Meshtastic); microSD externa en los pines libres del conector
constexpr int PIN_GPS_RX = 34, PIN_GPS_TX = 12;
constexpr int PIN_SD_SCK = 14, PIN_SD_MISO = 2, PIN_SD_MOSI = 13;
constexpr int PIN_SD_CS = 25;
#elif defined(PLACA_LORA32)
// microSD integrada (SD_SCK 14, SD_MISO 2, SD_MOSI 15 y SD_CS 13 en
// variants/ttgo-lora32-v21new); GPS externo en UART1
constexpr int PIN_GPS_RX = 34, PIN_GPS_TX = 4;
constexpr int PIN_SD_SCK = 14, PIN_SD_MISO = 2, PIN_SD_MOSI = 15;
constexpr int PIN_SD_CS = 13;
#else
// Heltec V3: GPS y microSD externos en pines libres del conector
constexpr int PIN_GPS_RX = 47, PIN_GPS_TX = 48;
constexpr int PIN_SD_SCK = 5, PIN_SD_MISO = 6, PIN_SD_MOSI = 4;
constexpr int PIN_SD_CS = 7;
#endif
constexpr uint32_t GPS_BAUDIOS = 9600;   // NMEA de fábrica (u-blox)
