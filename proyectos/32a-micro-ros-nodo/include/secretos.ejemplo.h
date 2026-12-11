// Copia este archivo como secretos.h (que no se sube al repositorio)
// y pon los datos de tu red y del ordenador con el agente micro-ROS.
#pragma once
constexpr const char* WIFI_SSID = "mi-red";
constexpr const char* WIFI_CLAVE = "mi-clave";
constexpr uint8_t AGENTE_IP[4] = {192, 168, 1, 10};  // IP del PC
constexpr uint16_t AGENTE_PUERTO = 8888;              // UDP
