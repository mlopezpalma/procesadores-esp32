// Copia este archivo como secretos.h (no se sube al repositorio).
#pragma once
constexpr const char* WIFI_SSID = "mi-red";
constexpr const char* WIFI_CLAVE = "mi-clave";
constexpr const char* OTA_CLAVE = "cambia-esta-clave";  // ArduinoOTA
// JSON {"version": "1.0.1", "url": "http://.../firmware.bin"} que
// sirve el PC (python/rest/esp32_simulado_http.py). Vacío: no se usa.
constexpr const char* URL_VERSION =
    "http://192.168.1.10:8000/ota/version.json";
