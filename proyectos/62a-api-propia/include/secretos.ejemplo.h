// Copia este archivo como secretos.h (no se sube al repositorio).
#pragma once
constexpr const char* WIFI_SSID = "mi-red";
constexpr const char* WIFI_CLAVE = "mi-clave";
// Ficha que deben mandar Home Assistant y Python (32 caracteres
// aleatorios: python -c "import secrets;print(secrets.token_hex(16))")
constexpr const char* FICHA_API = "cambia-esta-ficha-de-la-placa";
