// Copia este archivo como secretos.h (no se sube al repositorio).
#pragma once
constexpr const char* WIFI_SSID = "mi-red";
constexpr const char* WIFI_CLAVE = "mi-clave";
// Servidor REST del PC (python/rest/esp32_simulado_http.py o el tuyo).
// Vacío: no se envía nada al PC.
constexpr const char* URL_PC = "http://192.168.1.10:8000/api/medidas";
