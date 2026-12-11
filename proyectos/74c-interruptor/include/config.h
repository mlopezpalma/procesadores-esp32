// Parámetros del interruptor 74c (cálculos en calculos/cap74.py).
#pragma once
#include <cstdint>

constexpr uint8_t EP_INTERRUPTOR = 1;      // el «default» de Z2M
constexpr uint32_t ESPERA_RED_MS = 5000;
constexpr uint32_t ESPERA_ENLACE_MS = 1000; // leer la tabla de enlaces
constexpr uint32_t ESPERA_LUZ_MS = 500;     // respuesta de la luz
constexpr uint32_t MODO_ENLACE_S = 180;     // despierto para Z2M
constexpr uint32_t PULSACION_LARGA_MS = 3000;
constexpr uint64_t VIGILIA_S = 24 * 3600;   // un despertar al día
