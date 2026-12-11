// Lo que la estación recuerda entre despertares: vive en la SRAM
// RTC, que el deep sleep no apaga (capítulo de memoria y bajo
// consumo). Un reinicio o un corte de batería lo borra: magia.
#pragma once
#include <Arduino.h>
#include "config.h"

constexpr uint32_t MAGIA = 0x72A00001;

struct EstadoRtc {
  uint32_t magia;
  uint32_t despertares;
  uint32_t msDespierto;      // del ciclo anterior
  uint32_t anunciadoEn;      // despertar del último descubrimiento
  bool wifiGuardada;         // canal y BSSID válidos
  uint8_t canal;
  uint8_t bssid[6];
  bool co2Pedido;            // hay un disparo único en marcha
  uint32_t disparos;         // disparos únicos desde el arranque
  bool scd41;                // false: es un SCD40
  float historia[HISTORIA];  // temperaturas; NAN = sin dato
};

extern EstadoRtc rtc;        // definido con RTC_DATA_ATTR en main
