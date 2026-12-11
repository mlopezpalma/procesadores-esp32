// Copia este archivo como secretos.h (no se sube al repositorio)
// y pon los datos de tu red. El programa compila sin secretos.h,
// pero entonces no conecta con ninguna red real.
#pragma once
constexpr const char* WIFI_SSID = "mi-red";
constexpr const char* WIFI_CLAVE = "mi-clave";
// IP fija: pon USAR_IP_FIJA a true y ajusta las direcciones.
constexpr bool USAR_IP_FIJA = false;
constexpr uint8_t IP_FIJA[4] = {192, 168, 1, 50};
constexpr uint8_t PUERTA[4] = {192, 168, 1, 1};
constexpr uint8_t MASCARA[4] = {255, 255, 255, 0};
constexpr uint8_t DNS1[4] = {192, 168, 1, 1};
