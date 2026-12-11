// Parámetros de la estación 73a: periodo, plazos y direcciones.
// Los números del presupuesto de energía salen de calculos/cap73.py.
#pragma once
#include <cstdint>

constexpr uint32_t PERIODO_S = 300;      // 5 min: el ritmo del SCD41
constexpr uint32_t PLAZO_WIFI_MS = 4000; // sin red: se duerme igual
constexpr uint32_t PLAZO_MQTT_MS = 2000; // conexión y confirmaciones
constexpr uint32_t ANUNCIO_CADA = 288;   // descubrimiento: 1 al día
constexpr uint8_t COMPLETO_CADA = 6;     // panel: 1 completo + 5
constexpr uint8_t HISTORIA = 36;         // 3 h de temperaturas
constexpr uint8_t BH1750_MTREG = 31;     // máximo ≈ 121 000 lx
constexpr uint8_t DIR_BME280 = 0x76, DIR_SCD4X = 0x62;
constexpr uint8_t DIR_BH1750 = 0x23;
constexpr float DIVISOR_VBAT = 2.0f;     // 1 MΩ + 1 MΩ
constexpr const char* VERSION = "1.0";
