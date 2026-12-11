// Radio LoRa de cada placa: pines, objeto de RadioLib 8.0.0 y arranque.
// Las placas con LoRa integrado toman los pines de su pins_arduino.h
// (núcleo 3.3.13) o de la variante de Meshtastic; las DevKit llevan un
// módulo por SPI con los pines elegidos en el capítulo.
#pragma once
#include <Arduino.h>
#include <RadioLib.h>
#include <SPI.h>

#if defined(PLACA_HELTEC_V3)
// Heltec WiFi LoRa 32 V3: ESP32-S3 + SX1262
// (variants/heltec_wifi_lora_32_V3)
constexpr int PIN_LORA_SCK = 9, PIN_LORA_MISO = 11, PIN_LORA_MOSI = 10;
constexpr int PIN_LORA_CS = 8, PIN_LORA_RST = 12;
constexpr int PIN_LORA_DIO1 = 14, PIN_LORA_BUSY = 13;
constexpr int PIN_VEXT = 36;   // a nivel bajo: pantalla y Vext
#define RADIO_SX1262 1
#elif defined(PLACA_S3_SX1262)
// ESP32-S3-DevKitC-1 + módulo SX1262 (pines FSPI por defecto del S3)
constexpr int PIN_LORA_SCK = 12, PIN_LORA_MISO = 13, PIN_LORA_MOSI = 11;
constexpr int PIN_LORA_CS = 10, PIN_LORA_RST = 4;
constexpr int PIN_LORA_DIO1 = 5, PIN_LORA_BUSY = 6;
#define RADIO_SX1262 1
#elif defined(PLACA_TBEAM) || defined(PLACA_LORA32)
// LilyGO T-Beam y TTGO LoRa32 V2.1: ESP32 + SX1276 (variants/tbeam
// y variants/ttgo-lora32-v21new); DIO0 avisa y DIO1 lo usa LoRaWAN
constexpr int PIN_LORA_SCK = 5, PIN_LORA_MISO = 19, PIN_LORA_MOSI = 27;
constexpr int PIN_LORA_CS = 18, PIN_LORA_RST = 23;
constexpr int PIN_LORA_DIO0 = 26, PIN_LORA_DIO1 = 33;
#else
// ESP32 DevKitC + RFM95W (SX1276) en el bus VSPI
constexpr int PIN_LORA_SCK = 18, PIN_LORA_MISO = 19, PIN_LORA_MOSI = 23;
constexpr int PIN_LORA_CS = 5, PIN_LORA_RST = 14;
constexpr int PIN_LORA_DIO0 = 26, PIN_LORA_DIO1 = 27;
#endif

// Canal y modulación comunes a los proyectos 51a, 51b, 51c y 51e.
// 869,525 MHz está en la subbanda h1.7 de la ERC Rec 70-03.
constexpr uint32_t FRECUENCIA_HZ = 869525000;
constexpr uint32_t ANCHO_BANDA_HZ = 125000;
constexpr uint8_t FACTOR_SF = 9;
constexpr uint8_t TASA_CR = 5;          // 4/5
constexpr int8_t POTENCIA_DBM = 14;
constexpr uint8_t SINCRONIA = 0x12;  // privada (LoRaWAN usa 0x34)

#if defined(RADIO_SX1262)
SX1262 radio = new Module(PIN_LORA_CS, PIN_LORA_DIO1, PIN_LORA_RST,
                          PIN_LORA_BUSY, SPI);
#else
SX1276 radio = new Module(PIN_LORA_CS, PIN_LORA_DIO0, PIN_LORA_RST,
                          PIN_LORA_DIO1, SPI);
#endif

// Arranca el bus SPI y la radio; devuelve el código de RadioLib.
int16_t iniciarRadio() {
#if defined(PLACA_HELTEC_V3)
  pinMode(PIN_VEXT, OUTPUT);
  digitalWrite(PIN_VEXT, LOW);
#endif
  SPI.begin(PIN_LORA_SCK, PIN_LORA_MISO, PIN_LORA_MOSI, PIN_LORA_CS);
#if defined(RADIO_SX1262)
  // Estas placas llevan un TCXO alimentado por DIO3 a 1,8 V
  radio.tcxoVoltage = RadioLibTCXOVoltage_t::Voltage1V8;
#endif
  ConfigLoRa_t cfg;
  cfg.frequency = FRECUENCIA_HZ;
  cfg.bandwidth = ANCHO_BANDA_HZ;
  cfg.spreadingFactor = FACTOR_SF;
  cfg.codingRate = TASA_CR;
  cfg.syncWord = SINCRONIA;
  cfg.power = POTENCIA_DBM;
  cfg.preambleLength = 8;
  return radio.begin(cfg);
}
