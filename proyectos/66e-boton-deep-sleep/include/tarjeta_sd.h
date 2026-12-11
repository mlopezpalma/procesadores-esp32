// La ranura microSD de cada placa de cámara, montada como /sdcard.
// ESP32-CAM y S3-EYE: SDMMC de 1 bit; XIAO ESP32S3 Sense: SPI.
#pragma once
#include <Arduino.h>
#include <FS.h>
#include <SD.h>
#include <SD_MMC.h>
#include <SPI.h>

#if CONFIG_IDF_TARGET_ESP32
// SDMMC con pines fijos: CLK 14, CMD 15, D0 2. En 1 bit quedan libres
// D1 (GPIO4, el flash) y D2/D3 (GPIO12 y GPIO13).
constexpr int SD_CLK = 14, SD_CMD = 15, SD_D0 = 2;
#elif CONFIG_IDF_TARGET_ESP32S3 && defined(PLACA_S3_EYE)
constexpr int SD_CLK = 39, SD_CMD = 38, SD_D0 = 40;  // BSP de Espressif
#else
#define SD_POR_SPI 1
constexpr int SD_CS = 21, SD_SCK = 7, SD_MISO = 8, SD_MOSI = 9;  // XIAO
#endif

// Monta la tarjeta y devuelve el sistema de archivos (o nullptr).
inline fs::FS* montarSD() {
#if defined(SD_POR_SPI)
  SPI.begin(SD_SCK, SD_MISO, SD_MOSI, SD_CS);
  if (!SD.begin(SD_CS, SPI, 20000000)) {
    return nullptr;
  }
  return &SD;
#else
#if !CONFIG_IDF_TARGET_ESP32
  SD_MMC.setPins(SD_CLK, SD_CMD, SD_D0);
#endif
  if (!SD_MMC.begin("/sdcard", true)) {   // true = modo de 1 bit
    return nullptr;
  }
  return &SD_MMC;
#endif
}
