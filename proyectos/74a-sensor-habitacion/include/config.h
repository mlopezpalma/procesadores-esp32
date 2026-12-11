// Parámetros del sensor 74a. Los números del presupuesto de energía
// salen de calculos/cap74.py.
#pragma once
#include <cstdint>

constexpr uint8_t EP_CLIMA = 10;          // temperatura y humedad
constexpr uint8_t EP_VENTANA = 11;        // zona IAS de contacto
constexpr uint32_t PERIODO_S = 300;       // informe periódico
constexpr uint32_t ESPERA_RED_MS = 10000; // reengancharse al padre
constexpr uint32_t ESPERA_ACK_MS = 1000;  // confirmación del informe
constexpr uint32_t ANTIRREBOTE_MS = 50;   // el reed rebota al cerrar
constexpr float DIVISOR_VBAT = 2.0f;
constexpr float VBAT_VACIA = 3.3f, VBAT_LLENA = 4.2f;   // LiPo
